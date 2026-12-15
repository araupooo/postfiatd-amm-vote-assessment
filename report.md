# Postfiatd AMM trading-fee vote safety assessment

Pinned upstream: postfiatorg/postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`. All file:line citations are at this commit, verified in a local checkout of the pinned commit.

Labels: [source-derived] = read directly from pinned source; [modelled] = deterministic harness model of that source, not a live node run; [unsupported] = not established by this pack.

## Source inventory [source-derived]
- `src/xrpld/app/tx/detail/AMMVote.cpp#L30-L34` checkExtraFeatures requires ammEnabled.
- `AMMVote.cpp#L36-L54` preflight: invalid asset pair rejected; trading fee over TRADING_FEE_THRESHOLD temBAD_FEE.
- `AMMVote.cpp#L56-L76` preclaim: missing AMM terNO_AMM; zero LP balance tecAMM_EMPTY; voter holds no LP tokens tecAMM_INVALID_TOKENS.
- `AMMVote.cpp#L78-L230` applyVote: prune non-LP slots, replace own vote, LP-weighted average fee, VOTE_MAX_SLOTS with smallest-holder eviction (deterministic tie-break), discounted auction fee derived from voted fee, zero fee clears fields.
- `AMMVote.cpp#L232-L246` doApply via Sandbox, applied only on success flag.

## Harness cases [modelled]
Deterministic model in `harness/ammvote.py`, unedited output in `evidence/harness.log`, fresh-clone transcript in `evidence/transcript.txt`. 17 cases:
valid-vote-alice, valid-vote-bob-weighted, vote-replacement, fee-too-high, fee-at-threshold, fee-zero, no-amm, empty-pool, non-lp-vote, slots-full-small-no-override, slots-full-big-overrides, amendment-off, amendment-gating-modelled, account-deletion-interaction-modelled, resource-exhaustion-10000-voters, shrunk-manifest, manifest-tamper (full SHA-256 digests printed).

## Findings
1. **HIGH** [modelled] Fee governance is plutocratic by design: LP-weighted average over at most VOTE_MAX_SLOTS, smallest holders evicted. A majority LP can set the fee alone. Remediation: traders check fee and vote concentration before routing size.
2. **MEDIUM** [source-derived] Stale votes self-clean only when someone votes: non-LP slots are pruned during applyVote, not on LP exit. Remediation: do not read vote slots as current without recomputing LP holdings.
3. **MEDIUM** [modelled] A too-small voter succeeds but changes nothing when slots are full (refresh-only). Remediation: wallets should warn when vote weight cannot enter slots.
4. **LOW** [source-derived] Fee cap and empty/invalid pool checks fail closed. Remediation: none.
5. **INFO** [unsupported] Live AMM amendment activation, auction-slot bidding interplay, and actual pool fees are not measured here.

## Claim-to-evidence index
- Vote weighting: [source-derived] AMMVote.cpp#L78-L230; cases valid-vote-alice, valid-vote-bob-weighted, vote-replacement, fee-zero.
- Bounds: [source-derived] AMMVote.cpp#L36-L54; cases fee-too-high, fee-at-threshold.
- Pool/LP checks: [source-derived] AMMVote.cpp#L56-L76; cases no-amm, empty-pool, non-lp-vote.
- Slot eviction: [source-derived] AMMVote.cpp#L150-L210; cases slots-full-small-no-override, slots-full-big-overrides.
- Amendments: [source-derived] AMMVote.cpp#L30-L34; cases amendment-off, amendment-gating-modelled.
- Account deletion: [modelled] case account-deletion-interaction-modelled.
- Resource exhaustion: [modelled] case resource-exhaustion-10000-voters.
- Manifest guards: [modelled] cases shrunk-manifest, manifest-tamper, full digests in evidence/harness.log.

## Reproduction
`git clone <repo> && cd <repo> && sha256sum -c evidence/SHA256SUMS && bash run_all.sh; echo exit=$?` — see `evidence/transcript.txt`. CI verifies the committed manifest before regeneration. Exit 0, `harness=PASS`.
