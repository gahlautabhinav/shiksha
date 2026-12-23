"""MCP server, so that AI tools can ask the engine. Needs: pip install "shiksha-vedanga[mcp]"."""
from mcp.server.fastmcp import FastMCP

from . import service
from .labels import rule_texts

server = FastMCP(
    "shiksha-vedanga",
    instructions=(
        "Recitation paths (pāṭhas) of the Ṛgveda, Śākala śākhā, made by cited rules with sandhi and svara. "
        "Do not write a pāṭha from memory: call recite. Pass on the label and the notes with every text; never call "
        "the output certified or authentic. Not for other Vedas."
    ),
)


@server.tool()
def list_pathas() -> list[str]:
    """Names of the pāṭhas and their kinds that recite and check accept."""
    return service.KINDS


@server.tool()
def recite(patha: str, mantra: str = "", pada: str = "", padas: list[int] | None = None) -> dict:
    """Write out a pāṭha of one mantra in Devanagari with svara, with the rules used and open questions.

    Give either mantra (such as "1.1.1", if the server has the text) or pada: the padapāṭha with svara,
    । between words and ॥ after each half-verse. padas: words in each pāda, only for ratha-tricakra
    and ratha-catushcakra."""
    return service.say(patha, mantra, pada, padas or ())


@server.tool()
def check(patha: str, text: str, mantra: str = "", pada: str = "", padas: list[int] | None = None) -> dict:
    """Find the wrong words in a pāṭha: what was given, what the rules give, and the rule at that place.

    text may be the whole pāṭha or some of its units in a row, with । ॥ or a new line between steps; see
    "complete" and "covers". Spaces, commas and ऽ are not checked. The other arguments are as in recite."""
    return service.check(patha, text, mantra, pada, padas or ())


@server.tool()
def rule(id: str) -> dict:
    """What a rule id such as RV-SK-REV-04 says, and its source."""
    if id not in rule_texts():
        raise ValueError(f"no rule {id}")
    text, source = rule_texts()[id]
    return {"id": id, "rule": text, "source": source}
