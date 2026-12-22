# 58A · Can we improve two score estimates without changing their difference?

**22 December 2026 UTC. New diagnostic after the initial [58](58-display-adjustment.md) results.** On the two smaller readers, a single adjusted reading improved mean squared error for each evidence view in isolation on all four transfers. Yet the change between views was estimated worse in three of four comparisons. Adjusting four readings improved the full-history score on all four, worsened the one-message score on Excel for Qwen by 0.33% and worsened the difference on all four. The one-reading ranking improvements on full evidence were below one point. These are local results after [the published code](https://github.com/chaoticcuriosity-io/real-turns/commit/cec9dac). The 7B grids are still incomplete and no partial scores have been examined.

## Which error matters?

For each paired test reading let e₀ and e₁ be errors relative to the corresponding raw reference means with full and selected evidence. Let m be their average and d be e₁ minus e₀. The following relation is an identity for every pair.

    (e₀² + e₁²) / 2 = m² + d² / 4

Thus the error of the midpoint can fall enough to offset deterioration in the difference. Also, the difference error is small when the two errors have a large positive cross-product relative to their separate sizes. Obtain the mean squared midpoint error, mean cross-product and the product of mean errors from the published 58 score tables. Subtracting the last from the preceding quantity gives the population covariance within each fold. Compute the pooled quantities separately. Cross-check against the measurements directly. This first part is arithmetic, not new evidence for a hypothesis about the model.

## Test a specific choice of estimate

This is a **paired offline estimate**. It requires both evidence views at inference. No selected-only reader could apply it without also reading the full history. No altered action, transcript, reference label, reviewer decision or synthetic task is involved.

For a given recorded proposal use the paired raw test probabilities from [58](58-display-adjustment.md). For the four-call comparison, first average within the fixed four-call schedule for each view. Let Δ be the raw selected probability minus the raw full-history probability. Let c be the average of the two separately adjusted probabilities using the four-meaning offset. Make the smallest change to c needed to return two numbers between zero and one while keeping their difference.

    h = |Δ| / 2
    z = min(1 − h, max(h, c))
    full estimate = z − Δ / 2
    selected estimate = z + Δ / 2

Here h is the half-distance between the two raw probabilities. The feasible midpoint closest to c is z. The difference of the two outputs must equal the raw difference to within 10⁻¹². The projection is allowed to hurt either level. Although it preserves the raw difference, that difference can already be wrong. No claim of recovering conflict probabilities, a correct decision or an optimal estimator.

* **Primary diagnostic.** Compare the projected estimates with the two raw four-call estimates against their original 384-display reference means. Call a joint gain supported only if **each view's** mean squared error falls strictly in **every** one of the four full/selected transfer pairs on the additional 7B readers. The unchanged difference is a code check. Never count it as a win. Use float64 and classify improvements of 10⁻¹² or less as ties.
* **Secondary.** Report the single-reading version for each reader and project. Report separate and paired error, adjustments reaching either boundary, and five-block variation. Check robustness of the four-call comparison by deleting each linked transfer group in turn with the fits frozen. Include the number meeting the joint criterion. Compare level errors with those of the two individually adjusted estimates, even if one is better. No threshold tuning, no extra search, no alternate fit, no new list or intervention claim.
* **Verification.** Rebuild the raw and adjusted estimates and match all original 58 score rows. Reconstruct the first two moments independently from the aggregate tables and test their agreement. Cross-check projection as a common shift added to both raw probabilities subject to their two bounds. Keep the original source, disclosure floors, inference embargo and transfer boundaries. Publish only aggregate measurements and counts. No per-proposal values or fitted weights. Do not turn a singleton projection event into a separate subgroup.

This method could be useful when reporting both level and change from the same paired evaluation. If it helps only the average of the two level errors, or one level in isolation, report the failure on the joint criterion. No practical deployment recommendation follows without reference labels.
