# DRAFT — Feature schema for your review (Phase 0)

This document proposes the combat observation and action encoding. **Nothing here is final** — please sign off before Phase 1 training.

## Structured observation (`encode_state()`)

Returns a `CombatObservation` dataclass:

### Player (`player`)
| Field | Type | Notes |
|-------|------|-------|
| hp, max_hp | int | Current / max HP |
| block, energy | int | Combat resources |
| strength, dexterity, artifact | int | Combat stats |
| powers | dict[int,int] | PlayerStatus enum → stack count |

### Enemies (`enemies`, up to 5 slots)
| Field | Type | Notes |
|-------|------|-------|
| id, name | int, str | MonsterId + name |
| hp, max_hp, block | int | |
| move | int | Current MMID (intent proxy) |
| intent_damage, intent_hits | int | From `getMoveBaseDamage` |
| poison, vulnerable, weak, artifact | int | Key debuffs/buffs |
| targetable, alive | bool | |

### Cards (hand / draw / discard / exhaust)
Each card: `{id, name, type, cost, base_cost, upgraded, unique_id, requires_target}`

### Relics & potions
- `relics`: list of RelicId ints (from GameContext; starter deck fight includes Burning Blood)
- `potions`: list of Potion enum ints per slot

### Meta
`turn`, `encounter`, `input_state`, `seed`, `floor_num`

## Flat vector (`flatten_observation()`) — optional baseline

**DRAFT dimensions (~7 + 5×8 + 10×3 + 3 = 118 floats):**
- Player scalars (normalized by hand-tuned maxima)
- 5 enemy slots × 8 features
- 10 hand slots × 3 features (card id, cost, upgraded)
- Pile sizes (draw/discard/exhaust)

**Open decisions for you:**
1. Use card id integers vs one-hot / learned embeddings?
2. Include full draw/discard piles or only counts?
3. Normalize by fixed maxima vs running stats?
4. Encode monster intent as MMID enum vs damage/hits only?
5. Include relic one-hot now or defer to full-run phase?

## Action space (`env/actions.py`)

Fixed index layout (size **111**):

| Block | Indices | Meaning |
|-------|---------|---------|
| Card play | 0–49 | `hand_idx * 5 + target_idx` (10 hand × 5 targets) |
| Potion | 50–79 | `potion_idx * 6 + target` (target 5 = discard/no-target) |
| End turn | 80 | Single action |
| Card select | 81–100 | `select_idx` for Discovery / Armaments / etc. |

**Open decisions:**
1. Is 10 hand slots enough (matches simulator max)?
2. Should card-select share indices with play-card space differently?
3. Include multi-card-select actions in Phase 0? (Currently mapped if simulator emits them.)

## Suggested test invariants (for your review)

Implemented in `tests/test_combat_env.py`:

1. ✅ `legal_actions()` actions all pass `CombatAction.is_valid()`
2. ✅ `legal_action_mask` consistent with `legal_actions()`
3. ✅ `clone()` → mutate clone → original unchanged
4. ✅ `restore()` round-trip from checkpoint
5. ✅ `step()` rejects illegal action index

**Proposed additional tests (not yet implemented — your call):**
- Deterministic replay: same seed + action sequence → identical terminal state
- Energy monotonicity: playing cards never increases energy without relevant powers
- HP bounds: player HP ∈ [0, max_hp] after every step
- Terminal immutability: no legal actions when `is_battle_over`
- Clone deep-equality: `encode_state(clone())` bitwise identical before any step
