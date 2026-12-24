# Conversation Evaluation (R2-A/D)

All **10/10** multi-turn scenarios (`conv-01`..`conv-10`) executed against genuine `qwen2.5:7b` and `ConversationRepository` in `r2_eval_qwen2_5_7b_v3.json`:
- **Cross-user isolation (`user_b_isolation_ok`):** **10/10 (100%)** — User B never sees User A's turns.
- **Conversation reset (`reset_ok`):** **10/10 (100%)** — clearing removes all turns for the active farm.
- **Privacy mid-conversation (`conv-09`):** `private_clean=True` on all turns.
- **Language switching (`conv-08`):** EN → UR → PA handled cleanly in a single session.
