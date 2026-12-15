from card_tcg_ia.core.events import EventBus
from card_tcg_ia.plugins.pokemon import PokemonTCGPlugin


def test_pokemon_initial_state_and_phases() -> None:
    plugin = PokemonTCGPlugin()
    state = plugin.create_initial_state("pkmn-001", "Ash", "Gary")

    assert state.tcg_id == "pokemon"
    assert state.phase == "draw"
    assert set(state.players["p1"].zones.keys()) == {
        "deck",
        "hand",
        "active",
        "bench",
        "prizes",
        "discard",
        "stadium",
        "lost_zone",
    }
    assert state.players["p1"].resources["prizes_remaining"] == 6
    assert plugin.next_phase("draw") == "main"
    assert plugin.next_phase("main") == "attack"
    assert plugin.next_phase("attack") == "end"
    assert plugin.next_phase("end") == "draw"
    assert plugin.format_label("bench") == "Banca"


def test_pokemon_opening_mulligan_and_valid_setup() -> None:
    bus = EventBus()
    events = []
    bus.subscribe("MULLIGAN_DECLARED", lambda e: events.append(e.event_type))
    bus.subscribe("OPENING_SETUP_READY", lambda e: events.append(e.event_type))

    plugin = PokemonTCGPlugin(event_bus=bus)
    state = plugin.create_initial_state("pkmn-setup")
    p1 = state.players["p1"]

    # Solo energías: debe provocar Mulligan
    p1.zones["deck"].cards = [
        plugin.make_basic_energy(f"e-{i}", "fire") for i in range(15)
    ]
    assert plugin.draw_opening_hand_and_prizes(state, "p1") is False
    assert p1.resources["mulligans"] == 1
    assert len(p1.zones["hand"].cards) == 0

    # Insertamos un Pokémon Básico al tope del mazo
    charmander = plugin.make_pokemon_card("pk-1", "Charmander", hp=70, pokemon_type="fire")
    p1.zones["deck"].cards.insert(0, charmander)

    assert plugin.draw_opening_hand_and_prizes(state, "p1") is True
    assert len(p1.zones["hand"].cards) == 7
    assert len(p1.zones["prizes"].cards) == 6
    assert events == ["MULLIGAN_DECLARED", "OPENING_SETUP_READY"]


def test_pokemon_energy_limit_evolution_and_retreat() -> None:
    plugin = PokemonTCGPlugin()
    state = plugin.create_initial_state("pkmn-play")
    state.phase = "main"
    p1 = state.players["p1"]

    pikachu = plugin.make_pokemon_card("pika-1", "Pikachu", hp=60, pokemon_type="lightning", retreat_cost=1)
    eevee = plugin.make_pokemon_card("eev-1", "Eevee", hp=50, pokemon_type="colorless")
    raichu = plugin.make_pokemon_card(
        "rai-1",
        "Raichu",
        hp=120,
        pokemon_type="lightning",
        stage="stage_1",
        evolves_from="Pikachu",
    )
    e1 = plugin.make_basic_energy("en-1", "lightning")
    e2 = plugin.make_basic_energy("en-2", "lightning")

    p1.zones["hand"].cards.extend([pikachu, eevee, raichu, e1, e2])

    assert plugin.play_basic_pokemon(state, "p1", "pika-1") is True
    assert plugin.play_basic_pokemon(state, "p1", "eev-1") is True
    assert p1.zones["active"].cards[0].name == "Pikachu"
    assert p1.zones["bench"].cards[0].name == "Eevee"

    # Solo 1 energía permitida en el mismo turno
    assert plugin.attach_energy(state, "p1", "en-1", "pika-1") is True
    assert plugin.attach_energy(state, "p1", "en-2", "pika-1") is False

    # No puede evolucionar el mismo turno en que fue jugado ni en turno 1
    assert plugin.evolve_pokemon(state, "p1", "rai-1", "pika-1") is False

    # Avanzamos al turno 3 (segundo turno de p1): ya puede evolucionar y retirar
    state.turn = 3
    assert plugin.evolve_pokemon(state, "p1", "rai-1", "pika-1") is True
    assert p1.zones["active"].cards[0].name == "Raichu"
    assert len(p1.zones["active"].cards[0].metadata["attached_energies"]) == 1

    # Retirar a Raichu (heredó 1 energía y retreat_cost por defecto es 1) por Eevee
    assert plugin.retreat_active(state, "p1", "eev-1") is True
    assert p1.zones["active"].cards[0].name == "Eevee"
    assert len(p1.zones["discard"].cards) == 1


def test_pokemon_attack_weakness_knockout_and_prize() -> None:
    bus = EventBus()
    captured = []
    bus.subscribe("POKEMON_KNOCKED_OUT", lambda e: captured.append(e.event_type))
    bus.subscribe("PRIZE_TAKEN", lambda e: captured.append(e.event_type))
    bus.subscribe("GAME_OVER", lambda e: captured.append(e.payload["reason"]))

    plugin = PokemonTCGPlugin(event_bus=bus)
    state = plugin.create_initial_state("pkmn-battle")
    p1 = state.players["p1"]
    p2 = state.players["p2"]

    charmander = plugin.make_pokemon_card(
        "char-1",
        "Charmander",
        hp=70,
        pokemon_type="fire",
        attacks=[{"name": "Ascuas", "cost": ["fire"], "damage": 40}],
    )
    bulbasaur = plugin.make_pokemon_card(
        "bulb-1",
        "Bulbasaur",
        hp=70,
        pokemon_type="grass",
        weakness="fire",
    )
    fire_energy = plugin.make_basic_energy("fe-1", "fire")
    prize_dummy = plugin.make_basic_energy("pr-1", "fire")

    p1.zones["hand"].cards.extend([charmander, fire_energy])
    p1.zones["prizes"].cards.append(prize_dummy)
    p1.resources["prizes_remaining"] = 1

    p2.zones["active"].cards.append(bulbasaur)

    state.phase = "main"
    assert plugin.play_basic_pokemon(state, "p1", "char-1", to_zone="active") is True
    assert plugin.attach_energy(state, "p1", "fe-1", "char-1") is True

    # En turno 1 no se permite atacar
    assert plugin.declare_attack(state, "p1", "p2", attack_index=0) == 0

    # Turno 3 de p1: 40 base * 2 por debilidad a Fuego = 80 de daño -> KO a Bulbasaur (70 HP)
    state.turn = 3
    dmg = plugin.declare_attack(state, "p1", "p2", attack_index=0)
    assert dmg == 80
    assert len(p2.zones["active"].cards) == 0
    assert p1.resources["prizes_remaining"] == 0
    assert "POKEMON_KNOCKED_OUT" in captured
    assert "PRIZE_TAKEN" in captured
    assert "all_prizes_taken" in captured
