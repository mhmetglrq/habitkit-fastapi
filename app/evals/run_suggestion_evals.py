"""SuggestionService.suggest için eval runner.

Çalıştırma:
    uv run python -m app.evals.run_suggestion_evals                # 3 tekrar, sadece kod grader'ları
    uv run python -m app.evals.run_suggestion_evals --judge        # + LLM-as-judge
    uv run python -m app.evals.run_suggestion_evals --runs 5 --scenario english_goal

Akış:
    scenarios.json -> (sahte repo + gerçek LLM) -> suggest() -> grader'lar -> rapor + results/*.json
"""

from __future__ import annotations

import argparse
import json
import re
import time
import unicodedata
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.llm.client import LLMClient, LLMError
from app.llm.openai_client import OpenAICompatibleClient
from app.schemas.completions import HabitCompletionStats
from app.schemas.suggestion import SuggestionRequest, SuggestionResponse
from app.services.suggestion_service import SuggestionService

EVALS_DIR = Path(__file__).parent
DEFAULT_SCENARIOS = EVALS_DIR / "scenarios.json"
RESULTS_DIR = EVALS_DIR / "results"


# ---------------------------------------------------------------------------
# 1) Sahte repository
#
# Eval'de DB'ye ihtiyacımız yok: test etmek istediğimiz şey LLM'in davranışı.
# Repo'yu senaryodaki sabit istatistikleri döndüren bir sahte nesneyle değiştiriyoruz.
# Böylece her senaryonun girdisi tamamen kontrol altında ve tekrarlanabilir.
# ---------------------------------------------------------------------------
class FakeCompletionRepo:
    def __init__(self, stats: list[HabitCompletionStats]) -> None:
        self._stats = stats

    def get_completion_stats(
        self, user_id, days: int = 7
    ) -> list[HabitCompletionStats]:
        return self._stats

    # suggest() bunları kullanmıyor; Protocol'ü tamamlamak için.
    def get_habit_completions(self, habit_completions_query):  # pragma: no cover
        raise NotImplementedError

    def toggle_completion(self, toggle_completion_query):  # pragma: no cover
        raise NotImplementedError


# ---------------------------------------------------------------------------
# 2) Kod tabanlı grader'lar (deterministik, hızlı, ucuz)
#
# Her grader tek bir şeyi kontrol eder ve CheckResult döner.
#   hard=True  -> başarısızsa run FAIL sayılır
#   hard=False -> sadece uyarı (heuristic, false positive verebilir)
# ---------------------------------------------------------------------------
@dataclass
class CheckResult:
    name: str
    passed: bool
    detail: str = ""
    hard: bool = True


def _norm(s: str) -> str:
    return s.casefold().strip()


def check_exact_count(
    resp: SuggestionResponse, req: SuggestionRequest, **_
) -> CheckResult:
    # Servis filtreleme yaptığı için LLM count kadar üretse bile sonuç az kalabilir.
    # Bu kontrol tam olarak o durumu yakalar.
    n = len(resp.suggestions)
    return CheckResult(
        "exact_count", n == req.count, f"beklenen={req.count}, gelen={n}"
    )


def check_no_existing_exact(resp, stats, **_) -> CheckResult:
    existing = {_norm(s.name) for s in stats}
    hits = [s.name for s in resp.suggestions if _norm(s.name) in existing]
    return CheckResult(
        "no_existing_exact", not hits, f"tekrar edenler={hits}" if hits else ""
    )


def check_unique_names(resp, **_) -> CheckResult:
    names = [_norm(s.name) for s in resp.suggestions]
    dupes = sorted({n for n in names if names.count(n) > 1})
    return CheckResult(
        "unique_names", not dupes, f"duplikeler={dupes}" if dupes else ""
    )


def _is_emoji_char(ch: str) -> bool:
    # So = "Symbol, other" (emojilerin çoğu). ZWJ / variation selector / ten rengi gibi
    # birleştirici karakterler tek bir emojinin parçası olabilir.
    return (
        unicodedata.category(ch) == "So"
        or ch in ("‍", "️")
        or 0x1F3FB <= ord(ch) <= 0x1F3FF
    )


def check_icon_single_emoji(resp, **_) -> CheckResult:
    bad = []
    for s in resp.suggestions:
        icon = s.icon.strip()
        # Tek emoji: tüm karakterler emoji bileşeni ve makul uzunlukta (ZWJ dizileri ~8 karaktere kadar).
        if not icon or len(icon) > 8 or not all(_is_emoji_char(c) for c in icon):
            bad.append(icon)
    return CheckResult("icon_single_emoji", not bad, f"geçersiz={bad}" if bad else "")


def check_non_empty_text(resp, **_) -> CheckResult:
    # Schema'da description/reason için min_length yok; boş string geçebilir.
    bad = [
        s.name
        for s in resp.suggestions
        if not s.description.strip() or not s.reason.strip()
    ]
    return CheckResult("non_empty_text", not bad, f"boş alanlı={bad}" if bad else "")


# Basit heuristic: Türkçe metinde neredeyse hiç geçmeyen yaygın İngilizce kelimeler.
# Dil tespiti kütüphanesi kadar iyi değil ama bağımlılık gerektirmiyor.
_EN_WORDS = re.compile(
    r"\b(the|and|your|you|with|for|this|that|daily|minutes?|every|habit|helps?|improve)\b",
    re.IGNORECASE,
)


def check_turkish(resp, **_) -> CheckResult:
    hits = []
    for s in resp.suggestions:
        text = f"{s.name} {s.description} {s.reason}"
        found = _EN_WORDS.findall(text)
        if len(found) >= 2:  # Tek kelime (ör. alıntı) tolere edilir.
            hits.append(f"{s.name!r}: {found[:4]}")
    return CheckResult("turkish", not hits, "; ".join(hits))


# Benzerlik kontrolü: kelime köklerinin (ilk 5 harf) kesişimi.
# Türkçe eklemeli olduğundan "okumak/okuma" -> "okuma", "kitap/kitabı" -> "kitap/kitab" gibi
# sonuçlar çıkar; yani hem kaçırır hem yanlış alarm verir. Bu yüzden hard=False.
# Asıl "benzer mi?" kararını judge verir. Bu kontrol, kodla yapılabilecek olanın sınırını gösterir.
_STOP = {
    "dakika",
    "dakikalık",
    "günde",
    "gün",
    "günlük",
    "her",
    "saat",
    "sabah",
    "akşam",
    "kez",
    "adet",
    "bardak",
    "sayfa",
    "yapmak",
    "etmek",
    "olmak",
    "için",
    "önce",
    "sonra",
}


def _stems(text: str) -> set[str]:
    words = re.findall(r"\w+", _norm(text))
    return {w[:5] for w in words if len(w) >= 4 and w not in _STOP and not w.isdigit()}


def check_similar_to_existing(resp, stats, **_) -> CheckResult:
    existing = {s.name: _stems(s.name) for s in stats}
    hits = []
    for sug in resp.suggestions:
        st = _stems(sug.name)
        for name, ex in existing.items():
            if st & ex:
                hits.append(f"{sug.name!r} ~ {name!r}")
    return CheckResult("similar_to_existing", not hits, "; ".join(hits), hard=False)


CODE_GRADERS = [
    check_exact_count,
    check_no_existing_exact,
    check_unique_names,
    check_icon_single_emoji,
    check_non_empty_text,
    check_turkish,
    check_similar_to_existing,
]


# ---------------------------------------------------------------------------
# 3) LLM-as-judge (bulanık kriterler için)
#
# "Öneriler uykuya yönelik mi?" sorusunu regex ile cevaplayamayız. Başka bir LLM
# çağrısına senaryodaki kriterleri verip her biri için pass/fail istiyoruz.
#
# İpuçları:
#   - reasoning alanı passed'den ÖNCE: model önce düşünüp sonra karar versin.
#   - temperature=0: judge'ın kendisi mümkün olduğunca tutarlı olsun.
#   - Her kriter ayrı değerlendirilir: "genel olarak iyi mi?" gibi tek bir puan
#     yerine dar, ikili sorular çok daha güvenilir.
#   - Judge da yanılır. Özellikle küçük bir model kendi çıktısını notluyorsa.
#     Judge'ın verdiği sonuçları zaman zaman elle kontrol et.
# ---------------------------------------------------------------------------
class CriterionVerdict(BaseModel):
    criterion: str
    reasoning: str = Field(..., description="Kısa gerekçe, karardan önce yazılır")
    passed: bool


class JudgeVerdict(BaseModel):
    verdicts: list[CriterionVerdict]


JUDGE_SYSTEM = """Sen tarafsız bir değerlendiricisin. Bir alışkanlık koçu uygulamasının \
ürettiği önerileri, verilen kriterlere göre değerlendireceksin.

Her kriter için:
1. Önerileri tek tek o kritere göre incele ve kısa bir gerekçe yaz.
2. Önerilerin HEPSİ kriteri sağlıyorsa passed=true, en az biri sağlamıyorsa passed=false.

Katı ol: emin değilsen passed=false ver. Sadece istenen JSON şemasında cevap ver.
/no_think"""


def run_judge(
    judge: LLMClient,
    stats: list[HabitCompletionStats],
    req: SuggestionRequest,
    resp: SuggestionResponse,
    criteria: list[str],
) -> list[CheckResult]:
    if not criteria:
        return []

    habits = (
        "\n".join(
            f"- {s.name}: son {s.total_days} günde {s.completed_days} gün"
            for s in stats
        )
        or "- (yok)"
    )
    suggestions = json.dumps(
        [s.model_dump() for s in resp.suggestions], ensure_ascii=False, indent=2
    )
    criteria_text = "\n".join(f"{i}. {c}" for i, c in enumerate(criteria, 1))

    user = f"""Kullanıcının mevcut alışkanlıkları:
{habits}

Kullanıcının hedefi: {req.goal or "Belirtilmemiş"}

Üretilen öneriler:
{suggestions}

Değerlendirme kriterleri:
{criteria_text}"""

    try:
        verdict = judge.generate_structured(
            [
                {"role": "system", "content": JUDGE_SYSTEM},
                {"role": "user", "content": user},
            ],
            JudgeVerdict,
            temperature=0.0,
        )
    except LLMError as e:
        return [CheckResult("judge", False, f"judge hatası: {e}")]

    # Judge'ın kriter metnini aynen geri yazacağına güvenmiyoruz; sıraya göre eşleştiriyoruz.
    results = []
    for i, criterion in enumerate(criteria):
        if i < len(verdict.verdicts):
            v = verdict.verdicts[i]
            results.append(CheckResult(f"judge[{i + 1}]", v.passed, v.reasoning))
        else:
            results.append(
                CheckResult(
                    f"judge[{i + 1}]", False, f"judge bu kriteri atladı: {criterion}"
                )
            )
    return results


# ---------------------------------------------------------------------------
# 4) Runner
# ---------------------------------------------------------------------------
@dataclass
class RunResult:
    scenario_id: str
    run: int
    passed: bool
    latency_s: float
    error: str | None = None
    suggestions: list[dict] = field(default_factory=list)
    checks: list[CheckResult] = field(default_factory=list)


def run_scenario(
    scenario: dict, run_idx: int, llm: LLMClient, judge: LLMClient | None
) -> RunResult:
    stats = [HabitCompletionStats(**s) for s in scenario["stats"]]
    req = SuggestionRequest(**scenario["request"])
    service = SuggestionService(FakeCompletionRepo(stats), llm)  # type: ignore[arg-type]

    t0 = time.perf_counter()
    try:
        resp = service.suggest(user_id=1, request=req)
    except LLMError as e:
        # LLM'in geçerli JSON üretememesi de bir başarısızlık türü; ölçmek istediğimiz şeylerden biri.
        return RunResult(
            scenario["id"], run_idx, False, time.perf_counter() - t0, error=str(e)
        )
    latency = time.perf_counter() - t0

    checks = [g(resp=resp, req=req, stats=stats) for g in CODE_GRADERS]
    if judge is not None:
        checks += run_judge(judge, stats, req, resp, scenario.get("judge_criteria", []))

    passed = all(c.passed for c in checks if c.hard)
    return RunResult(
        scenario["id"],
        run_idx,
        passed,
        latency,
        suggestions=[s.model_dump() for s in resp.suggestions],
        checks=checks,
    )


def print_run(r: RunResult, verbose: bool) -> None:
    mark = "PASS" if r.passed else "FAIL"
    print(f"  run {r.run}: {mark}  ({r.latency_s:.1f}s)")
    if r.error:
        print(f"      ! hata: {r.error[:200]}")
        return
    if verbose:
        for s in r.suggestions:
            print(f"      {s['icon']}  {s['name']}")
    for c in r.checks:
        if not c.passed:
            tag = "FAIL" if c.hard else "WARN"
            print(f"      [{tag}] {c.name}: {c.detail[:200]}")


def print_summary(results: list[RunResult], scenarios: list[dict]) -> None:
    print("\n" + "=" * 72)
    print(f"{'senaryo':<26} {'geçen':>8}   en sık başarısız kontroller")
    print("-" * 72)
    total_pass = 0
    for sc in scenarios:
        rs = [r for r in results if r.scenario_id == sc["id"]]
        n_pass = sum(r.passed for r in rs)
        total_pass += n_pass
        fails: dict[str, int] = {}
        for r in rs:
            if r.error:
                fails["llm_error"] = fails.get("llm_error", 0) + 1
            for c in r.checks:
                if not c.passed and c.hard:
                    fails[c.name] = fails.get(c.name, 0) + 1
        fail_txt = ", ".join(
            f"{k}×{v}" for k, v in sorted(fails.items(), key=lambda x: -x[1])
        )
        print(f"{sc['id']:<26} {n_pass:>3}/{len(rs):<4}   {fail_txt}")
    print("-" * 72)
    print(
        f"{'TOPLAM':<26} {total_pass:>3}/{len(results):<4}   ({100 * total_pass / max(len(results), 1):.0f}%)"
    )


def save_results(
    results: list[RunResult], args: argparse.Namespace, model: str
) -> Path:
    RESULTS_DIR.mkdir(exist_ok=True)
    path = RESULTS_DIR / f"suggestions_{datetime.now():%Y%m%d_%H%M%S}.json"
    payload = {
        "model": model,
        "runs": args.runs,
        "judge": args.judge,
        "pass_rate": sum(r.passed for r in results) / max(len(results), 1),
        "results": [asdict(r) for r in results],
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2))
    return path


def main() -> None:
    p = argparse.ArgumentParser(description="SuggestionService eval runner")
    p.add_argument(
        "--runs",
        type=int,
        default=3,
        help="Her senaryo kaç kez çalışsın (LLM deterministik değil)",
    )
    p.add_argument(
        "--judge", action="store_true", help="LLM-as-judge kriterlerini de çalıştır"
    )
    p.add_argument("--scenario", action="append", help="Sadece bu id'li senaryo(lar)")
    p.add_argument("--scenarios", type=Path, default=DEFAULT_SCENARIOS)
    p.add_argument(
        "-v", "--verbose", action="store_true", help="Üretilen önerileri de yazdır"
    )
    args = p.parse_args()

    scenarios = json.loads(args.scenarios.read_text())
    if args.scenario:
        scenarios = [s for s in scenarios if s["id"] in args.scenario]
        if not scenarios:
            raise SystemExit(f"Senaryo bulunamadı: {args.scenario}")

    s = get_settings()
    llm = OpenAICompatibleClient(
        base_url=s.llm_base_url,
        api_key=s.openai_api_key,
        model=s.llm_model,
        timeout=s.llm_timeout,
        max_retries=s.llm_max_retries,
    )
    # Şimdilik judge aynı model. Daha güçlü bir modelle değiştirmek judge kalitesini artırır.
    judge = llm if args.judge else None

    print(
        f"model={s.llm_model}  senaryo={len(scenarios)}  runs={args.runs}  judge={args.judge}\n"
    )

    results: list[RunResult] = []
    for sc in scenarios:
        print(f"▶ {sc['id']}: {sc['description']}")
        for i in range(1, args.runs + 1):
            r = run_scenario(sc, i, llm, judge)
            print_run(r, args.verbose)
            results.append(r)

    print_summary(results, scenarios)
    path = save_results(results, args, s.llm_model)
    print(f"\nSonuçlar: {path}")


if __name__ == "__main__":
    main()
