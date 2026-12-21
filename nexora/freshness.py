"""Conservative public-query routing. Retrieval time is not source publication time."""
import re
from . import conversation
CURRENT=re.compile(r"\b(current|currently|latest|today(?:'s)?|this (?:week|month|year)|right now|as of now|real[- ]time|live|recent(?:ly)?|breaking|up[- ]to[- ]date|now|tomorrow)\b",re.I)
FACT=re.compile(r"^\s*(?:what|when|where|which|who|why|how|is|are|did|does|do|tell me about|explain|compare|find|show me|give me|update me|news|headlines|stock|weather|price|score|forecast|current|latest|live|real[- ]time)\b",re.I)
PRIVATE=re.compile(r"\b(?:my|mine|me|i|we|our|password|api key|secret)\b",re.I)
def public_factual(q):
    if conversation.CASUAL.search(q) or conversation.NO_WEB.search(q):return False
    if not FACT.search(q):return False
    # The pronoun "me" in a conventional request is not private by itself.
    stripped=re.sub(r"\b(?:tell|show|give|update) me\b","",q,flags=re.I)
    return not PRIVATE.search(stripped)
def current(q):
    return public_factual(q) and (bool(CURRENT.search(q)) or bool(re.search(r"\b(?:stock price|stock quote|weather in|weather for|exchange rate|market price|sports score|flight status|election results|president|prime minister|ceo)\b",q,re.I)))
def requested(q,p,use_web=None):
    if conversation.NO_WEB.search(q) or use_web is False or p["search_policy"]=="offline":return False
    if use_web is True or conversation.explicit_web(q):return True
    return (p["search_policy"]=="auto" and current(q)) or (p["search_policy"]=="always" and public_factual(q))
