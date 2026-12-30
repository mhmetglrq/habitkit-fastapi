"""Fixed support messages. They are never written by the LLM and contain no phone numbers."""

_DEFAULT_LANGUAGE = "en"

SUPPORT_MESSAGES = {
    "en": (
        "It sounds like you may be going through something really hard, and you don't have "
        "to face it alone. Please reach out to someone you trust. If you or someone else "
        "may be in danger, contact your local emergency line right away."
    ),
    "tr": (
        "Zor bir dönemden geçiyor olabilirsin ve bununla tek başına baş etmek zorunda "
        "değilsin. Lütfen güvendiğin birine ulaş. Sen ya da bir başkası tehlikede "
        "olabilirse hemen yerel acil yardım hattına başvur."
    ),
}


def support_message(language: str) -> str:
    primary = language.split("-")[0].lower()
    return SUPPORT_MESSAGES.get(primary, SUPPORT_MESSAGES[_DEFAULT_LANGUAGE])
