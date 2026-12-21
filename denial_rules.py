"""Prespecified string indicators on the frozen error prefix. No trained classifier."""
import re

FLAGS={
    "denied":r"\bdenied\b",
    "rejected":r"\brejected\b",
    "approval":r"\bnot approved\b",
    "user_refusal":r"\buser (?:declined|refused)\b",
    "blocked":r"\bblocked by\b"
}
BROAD=r"\b(?:denied|rejected|not approved|user (?:declined|refused)|permission denied|blocked by)\b"
PERSON=r"(?:user|human|developer)"
REFUSAL=r"(?:denied|rejected|declined|refused|blocked|disallowed)"
ACTOR=(rf"\b{PERSON}\s+(?:(?:has|explicitly)\s+){{0,2}}{REFUSAL}\b|"
       rf"\b{REFUSAL}\s+by\s+(?:(?:a|the)\s+)?{PERSON}\b")
ACCESS=(r"\b(?:permission denied|access (?:is )?denied|eacces|eperm|erofs|operation not permitted|"
        r"read[- ]only file ?system|sandbox(?:ed|ing)?|http(?:/\d(?:\.\d)?)?\s*(?:error|status|code)?"
        r"[\s:]+(?:401|403))\b")


def classify(prefix):
    assert isinstance(prefix,str) and len(prefix)<=400
    def hit(pattern):
        return bool(re.search(pattern,prefix,re.IGNORECASE))
    fields={k:hit(v) for k,v in FLAGS.items()}
    assert hit(BROAD)==any(fields.values())
    return dict(**fields,broad=hit(BROAD),actor=hit(ACTOR),access=hit(ACCESS))
