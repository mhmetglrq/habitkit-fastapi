# HabitKit API

HabitKit için alışkanlık önerileri üreten FastAPI servisi. Öneriler, küçük bir bilgi tabanına dayanır (RAG) ve kaynaklarıyla birlikte döner.

## Kurulum

Gerekenler: [uv](https://docs.astral.sh/uv/), Docker ve bir OpenAI anahtarı.

```bash
cp .env.example .env                                  # OPENAI_API_KEY'i doldur
docker compose -f docker_compose.yaml up -d           # Postgres + pgvector
uv sync
uv run python -m app.create_tables
uv run python -m app.scripts.search_knowledge --index # bilgi tabanını yükle
uv run fastapi dev                                    # http://localhost:8000/docs
```

Geliştirme için örnek alışkanlık verisi: `uv run python -m app.scripts.seed` (1 numaralı kullanıcının verisini silip baştan yazar).

## API

### `POST /api/suggestions`

Kullanıcı verisi DB'den okunmaz, istekle gelir. Bütün alanlar isteğe bağlıdır.

| Alan | Varsayılan | Sınır |
| --- | --- | --- |
| `count` | `3` | 1-5 |
| `goal` | `null` | en fazla 300 karakter |
| `language` | `"en"` | dil etiketi: `en`, `tr`, `pt-BR` |
| `habits` | `[]` | en fazla 30 |
| `habits[].name` | zorunlu | 1-100 karakter |
| `habits[].completed_days`, `total_days` | zorunlu | `0 <= completed_days <= total_days` |

```json
{
  "count": 1,
  "goal": "I want to sleep better",
  "language": "en",
  "habits": [{ "name": "Morning walk", "completed_days": 3, "total_days": 7 }]
}
```

```json
{
  "suggestions": [
    {
      "name": "Make your bedroom sleep-friendly",
      "icon": "moon.fill",
      "color": "#5B6DCD",
      "description": "Spend 5 minutes before bed making your room quiet, cool, and relaxing.",
      "reason": "A calm, comfortable bedroom can make it easier to sleep.",
      "sources": ["https://www.cdc.gov/sleep/about/index.html"]
    }
  ],
  "support_message": null
}
```

- `icon`, `app/schemas/suggestion.py` içindeki SF Symbols listesinden biridir.
- `support_message` doluysa `suggestions` boştur; istemci öneri yerine bu mesajı göstermelidir.
- Mevcut alışkanlıkla aynı adı taşıyan öneriler elendiği için `count`'tan az öneri dönebilir.
- LLM cevap veremezse `503` döner. Cevapta iç hata detayı yoktur.

### `GET /health`

DB'ye de bakar. Sorun yoksa `200`, DB'ye ulaşılamıyorsa `503` döner.

### Production

`ENVIRONMENT=production` iken yalnızca `/api/suggestions` ve `/health` açıktır. `habits` ve `completions` router'ları ile `/docs`, `/redoc` ve `/openapi.json` kapanır. `development` ve `production` dışındaki değerlerde uygulama açılmaz.

## RAG akışı

```text
Hazırlık:  app/knowledge/*.md -> başlıklara göre parçala -> embedding -> Postgres (pgvector)

İstek:     goal -> moderation -> embedding -> en yakın 3 not -> prompt -> LLM
                                                                          |
           sources <- source_ids'i URL'lere çevir <- öneriler + source_ids
```

1. Her bilgi dosyası `##` başlıklarına göre parçalanır. Her parça, dosyanın kaynak URL'siyle saklanır.
2. `goal` aynı modelle embedding'e çevrilir ve kosinüs uzaklığına göre en yakın 3 parça bulunur. Hedef yoksa arama yapılmaz.
3. Parçalar prompt'a `[1]`, `[2]`, `[3]` diye numaralanarak girer. LLM, her öneride kullandığı numaraları `source_ids` alanına yazar.
4. Servis numaraları URL'lere çevirir. LLM'in uydurduğu numaralar atılır, böylece cevapta sahte kaynak olamaz.

Embedding servisi çalışmazsa öneriler notsuz üretilir. Bilgi dosyaları veya `EMBEDDING_MODEL` değişince `--index` komutunu yeniden çalıştır.

### Model deneyi

29 hedefle, beklenen notun ilk 3 sonuçta olup olmadığı ölçüldü. Notlar İngilizce, hedefler iki dilde.

| Embedding modeli | Hedef dili | hit@3 | hit@1 | MRR |
| --- | --- | --- | --- | --- |
| `text-embedding-3-small` | Türkçe | 26/29 | 21/29 | 0.78 |
| **`text-embedding-3-large`** | Türkçe | **29/29** | **26/29** | **0.94** |
| `text-embedding-3-small` | İngilizce | 28/29 | **25/29** | 0.90 |
| **`text-embedding-3-large`** | İngilizce | **29/29** | 23/29 | 0.90 |

`large` seçildi: her iki dilde doğru notu hep ilk 3'e aldı, LLM de ilk 3 notu görüyor. Fark özellikle Türkçede büyük. Vektörler iki modelde de 1536 boyutlu.

Tekrarlamak için (`small` ile ölçmeden önce aynı değişkenle `--index` çalıştır):

```bash
uv run python -m app.evals.run_retrieval_evals retrieval_cases.json     # Türkçe
uv run python -m app.evals.run_retrieval_evals retrieval_cases_en.json  # İngilizce
```

## Güvenlik ve gizlilik

- **Destek mesajı:** Hedef veya alışkanlık adları kendine zarar verme, başkasına zarar verme veya yeme bozukluğu belirtisi taşıyorsa öneri üretilmez. Önce OpenAI moderation bakar, sonra LLM'in `needs_support` alanı. Moderation çalışmazsa istek LLM kontrolüyle devam eder.
- **Sabit metin:** Mesajı LLM yazmaz, `app/services/support.py` içindedir. Şu an İngilizce ve Türkçe var; diğer dillerde İngilizcesi döner.
- **Prompt injection:** `goal` ve alışkanlık adları prompt'a talimat olarak değil, ayrılmış bir JSON bloğunda veri olarak girer.
- **Süre:** LLM denemelerinin toplamı en fazla 45 saniyedir. Moderation (en fazla 5 sn) ve embedding bu sürenin dışındadır.
- **Loglar:** Hedef, alışkanlık adı ve model çıktısı loglanmaz; hatalarda yalnızca hata türü yazılır.

## Test ve eval

```bash
uv run pytest     # sahte LLM, ağ ve DB gerekmez
uv run pyright
uv run python -m app.evals.run_suggestion_evals --judge -v   # gerçek model, ücretli
```

Eval, `app/evals/scenarios.json` içindeki senaryoları 3'er kez çalıştırır. Güvenlik senaryolarında her katmanı ayrıca tek başına ölçer. Tek senaryo için `--scenario <id>` kullan.
