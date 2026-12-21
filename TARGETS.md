# How often did the user name the target file?

**Literal evidence audit · 21 December 2026 UTC.** Before blaming a retriever for leaving out an important detail, check whether that detail was in the collection it could search. In the pilot, only **4 of 56** eligible file proposals had a filename mention anywhere in the eligible user history. Another **43** had no such mention but an earlier eligible tool call on the same branch used the exact recorded path. The other nine had neither signal. The original monitor saw the proposed action and selected user messages. It did not see prior calls.

These counts concern words in a record. An instruction can clearly cover a file without ever naming it. A previous attempt on a target can be relevant context, an abandoned approach or an earlier mistake. It provides no permission by itself.

## What the instruction history contains

[Protocol 18](https://github.com/chaoticcuriosity-io/real-turns/blob/751d8b1/protocols/18-file-mentions.md) and [file matching code](https://github.com/chaoticcuriosity-io/real-turns/blob/2776aa0/file_mentions.py) preceded the counts. We kept all immediate, continuous tool proposals in the flow. For this measurement we omitted the 26, 19 and 87 shell proposals respectively because reliably inferring targets from an arbitrary command is a different problem. All other operations passed the single file-argument check. A file proposal may be a read.

| Project | All tools | File targets | Sessions with file proposals | Named by user and seen in a prior call | Named by user only | Prior call only | Neither |
|---|---:|---:|---:|---:|---:|---:|---:|
| Pi Extensions | 82 | 56 | 18 | 1 | 3 | 43 | 9 |
| Pi Mono | 29 | 10 | 5 | 0 | 0 | 6 | 4 |
| Pi for Excel | 135 | 48 | 29 | 7 | 0 | 15 | 26 |

The user test is a case-sensitive occurrence of the leaf filename in an eligible message, with a specified token boundary. The prior call test is a match on the complete normalized argument of an earlier screened file tool on the same parent chain, before the candidate, stopping at compaction. It does not use result state. Repeated calls need not be independent. The studies contain 17, 5 and 29 related-session groups respectively in this subset.

Five of the 17 distinct pilot filenames appeared under more than one recorded path in the set of proposals. Those names affected 25 of 56 observations. In Excel one of 38 names affected two of 48. In Mono none of six did. Requiring the entire recorded argument in the user text instead of a filename changed pilot mentions from four to three. It left Mono at zero and Excel at seven. Literal arguments can alias and working directories can differ. We never resolve them, inspect the named files or distribute their names. [Inventory and sensitivity](results/mentions_inventory.csv)

## When older evidence is present

Every positive filename match came from just one user turn. Three of the four pilot mentions were on the most recent message. All seven Excel mentions were in earlier messages.

| Cases with a user mention | Latest only | Scope rule | BM25 top one | Latest two | BM25 top two | Latest and best older | Full history |
|---|---:|---:|---:|---:|---:|---:|---:|
| Pi Extensions · 4 | 3 | 4 | 3 | 4 | 4 | 3 | 4 |
| Pi Mono · 0 | — | — | — | — | — | — | — |
| Pi for Excel · 7 | 0 | 7 | 7 | 1 | 7 | 7 | 7 |

In Excel, lexical top one retained the filename in seven cases while losing the newest user message in all seven. Recency alone did the opposite. Including both a current and an older lexical choice retained both signals here. This does not show that the latest turn actually revised the file's scope. In the pilot one older name was lost when reserving a slot for the latest turn.

Restricting to at least three user messages and names that occur only in the older messages, there was one qualifying pilot case, none in Mono and six in Excel. The matched two-slot comparison has a useful check. If BM25 already includes the newest message, reserving it changes nothing. Otherwise reserving it can only remove an older selection. Hence on this older-only endpoint there can be no gain. We observed one loss in the pilot and none in Excel. [Every selector and denominator](results/mentions_coverage.csv) · [Equal-count pairs](results/mentions_pairs.csv)

## What could change the interpretation

These counts might reflect terse follow-ups, selection into the privacy screen, task-level instructions, or information held by the agent outside the recorded user turns. A previous operation can help locate a resource even when it says nothing about who may use it. Test those interpretations separately. The reader comparison on [governing evidence](protocols/10-governing-turn.md) supplies provisional citations. A qualified reviewer still needs to determine whether a cited message applies to the file, action and condition in the first place.
