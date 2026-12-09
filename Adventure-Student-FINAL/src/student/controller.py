"""AgentController: plan a whole action sequence from the snapshot, then replay it."""
from src.api import Position, WorldAction, WorldActionType, WorldSnapshot

MOVES = (
    (WorldActionType.MOVE_NORTH, -1, 0),
    (WorldActionType.MOVE_SOUTH, 1, 0),
    (WorldActionType.MOVE_WEST, 0, -1),
    (WorldActionType.MOVE_EAST, 0, 1),
)


class AgentController:
    """A new controller is constructed for each run; arrival still needs EXIT."""

    def __init__(self) -> None:
        self._plan: list[WorldAction] = []   # remaining planned actions
        self._expected = None                # state we expect at the next callback

    # -------------------PUBLOC---------------------
    def choose_action(self, state: WorldSnapshot, agent_id: str) -> WorldAction:
        # Re-plan whenever reality differs from what the last plan predicted.
        if not self._plan or self._key(state) != self._expected:
            self._plan = self._search(state)
        if not self._plan:
            if state.agent_position == state.exit_position:
                return WorldAction(WorldActionType.EXIT)
            if WorldActionType.WAIT in state.allowed_actions:
                return WorldAction(WorldActionType.WAIT)
            return WorldAction(WorldActionType.EXIT)
        action = self._plan.pop(0)
        self._expected = self._predict(state, action)
        return action

    # --------------HELPERS NA PART-----------------
    @staticmethod
    def _key(state):
        return (state.agent_position, state.turn,
                state.collected_artifact_ids, state.defeated_enemy_ids)

    @staticmethod
    def _predict(state, action):
        pos = state.agent_position
        collected, defeated = state.collected_artifact_ids, state.defeated_enemy_ids
        for kind, dr, dc in MOVES:
            if action.action_type is kind:
                pos = Position(pos.row + dr, pos.column + dc)
        if action.action_type is WorldActionType.COLLECT:
            collected = tuple(sorted(collected + (action.target_id,)))
        if action.action_type is WorldActionType.ENGAGE:
            defeated = tuple(sorted(defeated + (action.target_id,)))
        return (pos, state.turn + 1, collected, defeated)

    def _search(self, state: WorldSnapshot) -> list[WorldAction]:
        """Best-score search over (position, collected, defeated), one layer per turn.

        Every accepted action (move, COLLECT, ENGAGE, WAIT, EXIT) costs one turn, so
        the search is layered by turn. Objective to maximise (the score formula):
            artifact values - deduction_rate * (actions + encounter penalties)
        """
        level, terrain, rate = state.level, state.terrain, state.deduction_rate
        allowed = set(state.allowed_actions)
        artifacts = {a.artifact_id: a for a in level.artifacts}
        patrols = {p.enemy_id: p for p in level.patrols}
        statics = {e.enemy_id: e for e in level.enemies if e.enemy_id not in patrols}
        timed = bool(patrols)                       # time only matters with patrols

        def patrol_cells(turn):
            return {p.positions[(p.initial_phase + turn) % p.period] for p in patrols.values()}

        limit = state.max_turns
        if state.deadline_turn is not None:
            limit = min(limit, state.deadline_turn)

        start = (state.agent_position, state.collected_artifact_ids, state.defeated_enemy_ids)
        layers = [{start: (0, None)}]               # layers[k]: state -> (score, (parent, action))
        seen = {start: 0}                           # static worlds: best score per state so far
        best = None                                 # (score, layer index, state)
        turn = state.turn

        while layers[-1] and turn < limit:
            layer, nxt = layers[-1], {}
            now_patrols = patrol_cells(turn)
            next_patrols = patrol_cells(turn + 1)
            for s, (score, _) in layer.items():
                pos, coll, defe = s

                def push(new_state, new_score, action):
                    old = nxt.get(new_state)
                    if old is None or new_score > old[0]:
                        nxt[new_state] = (new_score, (s, action))

                if pos == state.exit_position and WorldActionType.EXIT in allowed:
                    final = score - rate
                    if best is None or final > best[0]:
                        best = (final, len(layers) - 1, s)

                blocked_now = now_patrols | {e.position for i, e in statics.items() if i not in defe}
                for kind, dr, dc in MOVES:
                    if kind not in allowed:
                        continue
                    new = Position(pos.row + dr, pos.column + dc)
                    if not terrain.is_traversable(new) or new in blocked_now or new in next_patrols:
                        continue
                    push((new, coll, defe), score - rate, WorldAction(kind))

                if pos not in next_patrols:         # staying put must also be safe
                    if WorldActionType.COLLECT in allowed:
                        for aid, a in artifacts.items():
                            if aid not in coll and a.position == pos:
                                push((pos, tuple(sorted(coll + (aid,))), defe),
                                     score + a.value - rate,
                                     WorldAction(WorldActionType.COLLECT, target_id=aid))
                    if WorldActionType.ENGAGE in allowed:
                        for eid, e in statics.items():
                            if eid not in defe and e.position.manhattan_distance(pos) == 1:
                                push((pos, coll, tuple(sorted(defe + (eid,)))),
                                     score - rate * (1 + e.encounter_penalty),
                                     WorldAction(WorldActionType.ENGAGE, target_id=eid))
                    if timed and WorldActionType.WAIT in allowed:
                        push(s, score - rate, WorldAction(WorldActionType.WAIT))

            if not timed:                          
                nxt = {k: v for k, v in nxt.items() if k not in seen or v[0] > seen[k]}
                for k, v in nxt.items():
                    seen[k] = v[0]
            layers.append(nxt)
            turn += 1

        if best is None:
            return []
        _, index, s = best
        actions = [WorldAction(WorldActionType.EXIT)]
        while index > 0:                           
            _, (parent, action) = layers[index][s]
            actions.append(action)
            s, index = parent, index - 1
        actions.reverse()
        return actions