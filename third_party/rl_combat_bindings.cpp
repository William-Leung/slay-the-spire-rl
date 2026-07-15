// Extra pybind11 bindings for combat-scoped RL (BattleContext + legal actions).
// Linked into the sts_lightspeed slaythespire module at build time.

#include "rl_combat_bindings.h"

#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

#include <sstream>
#include <vector>

#include "combat/BattleContext.h"
#include "combat/CardManager.h"
#include "combat/InputState.h"
#include "constants/MonsterMoves.h"
#include "game/GameContext.h"
#include "sim/search/Action.h"
namespace py = pybind11;
using namespace sts;

namespace {

void tryPushAction(std::vector<search::Action> &actions, const BattleContext &bc, search::Action action) {
    if (action.isValidAction(bc)) {
        actions.push_back(action);
    }
}

std::vector<search::Action> enumerateLegalActions(const BattleContext &bc) {
    std::vector<search::Action> actions;

    if (bc.outcome != Outcome::UNDECIDED) {
        return actions;
    }

    switch (bc.inputState) {
        case InputState::PLAYER_NORMAL:
            for (int handIdx = 0; handIdx < CardManager::MAX_HAND_SIZE; ++handIdx) {
                for (int targetIdx = 0; targetIdx < 5; ++targetIdx) {
                    tryPushAction(actions, bc, search::Action(search::ActionType::CARD, handIdx, targetIdx));
                }
            }
            for (int potionIdx = 0; potionIdx < 5; ++potionIdx) {
                for (int targetIdx = -1; targetIdx < 5; ++targetIdx) {
                    tryPushAction(actions, bc, search::Action(search::ActionType::POTION, potionIdx, targetIdx));
                }
            }
            tryPushAction(actions, bc, search::Action(search::ActionType::END_TURN));
            break;
        case InputState::CARD_SELECT:
            return search::Action::enumerateCardSelectActions(bc);
        default:
            break;
    }

    return actions;
}

py::dict cardInstanceToDict(const CardInstance &c) {
    py::dict d;
    d["id"] = static_cast<int>(c.getId());
    d["name"] = c.getName();
    d["type"] = static_cast<int>(c.getType());
    d["cost"] = c.costForTurn;
    d["base_cost"] = c.cost;
    d["upgraded"] = c.isUpgraded();
    d["unique_id"] = c.getUniqueId();
    d["requires_target"] = c.requiresTarget();
    return d;
}

py::dict monsterToDict(const BattleContext &bc, const Monster &m) {
    py::dict d;
    d["idx"] = m.idx;
    d["id"] = static_cast<int>(m.id);
    d["name"] = m.getName();
    d["hp"] = m.curHp;
    d["max_hp"] = m.maxHp;
    d["block"] = m.block;
    d["alive"] = m.isAlive();
    d["targetable"] = m.isTargetable();
    d["move"] = static_cast<int>(m.moveHistory[0]);
    d["strength"] = m.strength;
    d["weak"] = m.weak;
    d["vulnerable"] = m.vulnerable;
    d["poison"] = m.poison;
    d["artifact"] = m.artifact;
    const auto dmg = m.getMoveBaseDamage(bc);
    d["intent_damage"] = dmg.damage;
    d["intent_hits"] = dmg.attackCount;
    return d;
}

py::list cardPileToList(const std::vector<CardInstance> &pile) {
    py::list out;
    for (const auto &card : pile) {
        out.append(cardInstanceToDict(card));
    }
    return out;
}

#ifdef sts_card_manager_use_fixed_list
template <typename ListT>
py::list cardFixedListToList(const ListT &pile) {
    py::list out;
    for (const auto &card : pile) {
        out.append(cardInstanceToDict(card));
    }
    return out;
}
#endif

}  // namespace

namespace sts_rl {

void bind_combat(pybind11::module_ &m) {
    py::enum_<Outcome>(m, "BattleOutcome")
        .value("UNDECIDED", Outcome::UNDECIDED)
        .value("PLAYER_VICTORY", Outcome::PLAYER_VICTORY)
        .value("PLAYER_LOSS", Outcome::PLAYER_LOSS);

    py::enum_<InputState>(m, "InputState")
        .value("EXECUTING_ACTIONS", InputState::EXECUTING_ACTIONS)
        .value("PLAYER_NORMAL", InputState::PLAYER_NORMAL)
        .value("CARD_SELECT", InputState::CARD_SELECT);

    py::enum_<search::ActionType>(m, "ActionType")
        .value("CARD", search::ActionType::CARD)
        .value("POTION", search::ActionType::POTION)
        .value("SINGLE_CARD_SELECT", search::ActionType::SINGLE_CARD_SELECT)
        .value("MULTI_CARD_SELECT", search::ActionType::MULTI_CARD_SELECT)
        .value("END_TURN", search::ActionType::END_TURN);

    py::class_<search::Action>(m, "CombatAction")
        .def(py::init<>())
        .def(py::init<search::ActionType>())
        .def(py::init<search::ActionType, int>())
        .def(py::init<search::ActionType, int, int>())
        .def(py::init<std::uint32_t>())
        .def("action_type", &search::Action::getActionType)
        .def("source_idx", &search::Action::getSourceIdx)
        .def("target_idx", &search::Action::getTargetIdx)
        .def("select_idx", &search::Action::getSelectIdx)
        .def("bits", [](const search::Action &a) { return a.bits; })
        .def("is_valid", &search::Action::isValidAction)
        .def("execute", &search::Action::execute)
        .def("__repr__", [](const search::Action &a, const BattleContext &bc) {
            std::ostringstream oss;
            a.printDesc(oss, bc);
            return oss.str();
        });

    py::class_<BattleContext>(m, "BattleContext")
        .def(py::init<>())
        .def(
            "init",
            [](BattleContext &bc, const GameContext &gc, MonsterEncounter encounter) {
                bc = BattleContext();
                bc.init(gc, encounter);
            },
            py::arg("game_context"),
            py::arg("encounter"))
        .def("clone", [](const BattleContext &bc) { return BattleContext(bc); })
        .def("restore", [](BattleContext &bc, const BattleContext &snapshot) { bc = snapshot; })
        .def_property_readonly("outcome", [](const BattleContext &bc) { return bc.outcome; })
        .def_property_readonly("input_state", [](const BattleContext &bc) { return bc.inputState; })
        .def_property_readonly("is_battle_over", [](const BattleContext &bc) { return bc.isBattleOver; })
        .def_property_readonly("turn", [](const BattleContext &bc) { return bc.turn; })
        .def_property_readonly("encounter", [](const BattleContext &bc) { return bc.encounter; })
        .def_property_readonly("seed", [](const BattleContext &bc) { return bc.seed; })
        .def_property_readonly("floor_num", [](const BattleContext &bc) { return bc.floorNum; })
        .def_property_readonly("player_hp", [](const BattleContext &bc) { return bc.player.curHp; })
        .def_property_readonly("player_max_hp", [](const BattleContext &bc) { return bc.player.maxHp; })
        .def_property_readonly("player_energy", [](const BattleContext &bc) { return bc.player.energy; })
        .def_property_readonly("player_block", [](const BattleContext &bc) { return bc.player.block; })
        .def_property_readonly("player_strength", [](const BattleContext &bc) { return bc.player.strength; })
        .def_property_readonly("player_dexterity", [](const BattleContext &bc) { return bc.player.dexterity; })
        .def_property_readonly("player_artifact", [](const BattleContext &bc) { return bc.player.artifact; })
        .def_property_readonly("cards_in_hand", [](const BattleContext &bc) { return bc.cards.cardsInHand; })
        .def_property_readonly("potion_capacity", [](const BattleContext &bc) { return bc.potionCapacity; })
        .def("get_hand", [](const BattleContext &bc) {
            py::list out;
            for (int i = 0; i < bc.cards.cardsInHand; ++i) {
                out.append(cardInstanceToDict(bc.cards.hand[i]));
            }
            return out;
        })
        .def("get_draw_pile", [](const BattleContext &bc) {
#ifdef sts_card_manager_use_fixed_list
            return cardFixedListToList(bc.cards.drawPile);
#else
            return cardPileToList(bc.cards.drawPile);
#endif
        })
        .def("get_discard_pile", [](const BattleContext &bc) {
#ifdef sts_card_manager_use_fixed_list
            return cardFixedListToList(bc.cards.discardPile);
#else
            return cardPileToList(bc.cards.discardPile);
#endif
        })
        .def("get_exhaust_pile", [](const BattleContext &bc) {
#ifdef sts_card_manager_use_fixed_list
            return cardFixedListToList(bc.cards.exhaustPile);
#else
            return cardPileToList(bc.cards.exhaustPile);
#endif
        })
        .def("get_monsters", [](const BattleContext &bc) {
            py::list out;
            for (int i = 0; i < bc.monsters.monsterCount; ++i) {
                out.append(monsterToDict(bc, bc.monsters.arr[i]));
            }
            return out;
        })
        .def("get_potions", [](const BattleContext &bc) {
            py::list out;
            for (int i = 0; i < bc.potionCapacity; ++i) {
                out.append(static_cast<int>(bc.potions[i]));
            }
            return out;
        })
        .def("get_player_powers", [](const BattleContext &bc) {
            py::dict out;
            for (const auto &[status, amount] : bc.player.statusMap) {
                out[py::int_(static_cast<int>(status))] = amount;
            }
            return out;
        })
        .def("execute_actions", [](BattleContext &bc) { bc.executeActions(); });

    m.def("enumerate_legal_actions", &enumerateLegalActions, py::arg("battle_context"));
    m.def(
        "create_combat_game_context",
        [](CharacterClass cc, std::uint64_t seed, int ascension, int floor_num, int cur_hp, int max_hp) {
            GameContext gc(cc, seed, ascension);
            gc.floorNum = floor_num;
            gc.curHp = cur_hp;
            gc.maxHp = max_hp;
            return gc;
        },
        py::arg("character_class"),
        py::arg("seed"),
        py::arg("ascension") = 0,
        py::arg("floor_num") = 1,
        py::arg("cur_hp") = 80,
        py::arg("max_hp") = 80);
}

}  // namespace sts_rl
