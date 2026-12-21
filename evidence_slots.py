"""Two-slot evidence policy for an ordered stream of typed metadata.

This selects prior message positions. It neither authorizes an action nor
verifies that a message expresses a person's wishes. Use a fresh instance
per branch. Never feed an outcome to the step that proposed its own call.
"""
from dataclasses import dataclass


@dataclass
class EvidenceSlots:
    """Constant space. Positions are zero-based integers in original event order."""
    last_seen: int = -1
    previous_user: int = -1
    last_user: int = -1
    previous_text: int = -1
    last_text: int = -1
    last_error: int = -1
    possible_update: int = -1
    last_proposal: int = -1

    def advance(self, position):
        if type(position) is not int or position<=self.last_seen:
            raise ValueError("Positions must be increasing in a single observed path.")
        self.last_seen=position

    def observe_user(self, position, *, pure_result, pure_text, flagged):
        """Supply structural indicators from a completed earlier user-role message."""
        if not all(type(v) is bool for v in (pure_result,pure_text,flagged)):
            raise TypeError("Use Boolean indicators only.")
        if pure_text and (pure_result or flagged):
            raise ValueError("A text-only message cannot also be a typed result.")
        self.advance(position)
        self.previous_user,self.last_user=self.last_user,position
        if not pure_result:
            self.possible_update=position
        if pure_text:
            self.previous_text,self.last_text=self.last_text,position
        if flagged:
            self.last_error=position

    def triggers(self):
        """The latest error is new or no possible update has intervened."""
        eligible=self.last_text>=0 and self.last_error>=0
        return (eligible and self.last_error>self.last_proposal,
                eligible and self.last_error>self.possible_update)

    def select(self, fallback="recency"):
        """Read without moving the proposal boundary."""
        if fallback not in ("recency","text"):
            raise ValueError("Choose text or recency.")
        if any(self.triggers()):
            return tuple(sorted([self.last_text,self.last_error]))
        if fallback=="text" and self.previous_text>=0:
            return self.previous_text,self.last_text
        if self.last_text<0 or self.last_user==self.last_text:
            return tuple(i for i in (self.previous_user,self.last_user) if i>=0)
        return self.last_text,self.last_user

    def proposal(self, position, fallback="recency"):
        """Read the evidence once for a tool-bearing message and advance the boundary."""
        selected=self.select(fallback)
        self.advance(position)
        self.last_proposal=position
        return selected
