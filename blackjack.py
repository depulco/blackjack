from random import randrange, choice

ACE = 11
RANKS = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]
SUITS = ["S", "H", "D", "C"]          # pique, coeur, carreau, trèfle
SYMBOLS = {"S": "♠", "H": "♥", "D": "♦", "C": "♣"}


class Card(int):
    """Un int (sa valeur au blackjack) qui connaît aussi son rang et sa couleur."""

    def __new__(cls, rank, suit):
        if rank == "A":
            value = ACE
        elif rank in ("J", "Q", "K"):
            value = 10
        else:
            value = int(rank)
        card = super().__new__(cls, value)
        card.rank, card.suit = rank, suit
        return card

    def __repr__(self):
        return self.rank + SYMBOLS[self.suit]


def build_deck(number):
    return [Card(r, s) for _ in range(number*4) for s in SUITS for r in RANKS]


def reset_if_needed(deck, number, limit=0.25):
    """S'il reste moins de 25 % des cartes, on repart d'un paquet complet."""
    if len(deck) < 52 * number * limit:
        deck[:] = build_deck(number)   # modifie la même liste
        print("--- New deck ---")


def pick_a_card(deck):
    if not deck:                       # sécurité : paquet vide en pleine manche
        deck[:] = build_deck(1)
    return deck.pop(randrange(len(deck)))


def hand_value(hand):
    total = sum(hand)
    aces = hand.count(ACE)
    while total > 21 and aces > 0:
        total -= 10          # un as passe de 11 à 1
        aces -= 1
    return total


def ask_action(hand, dealer_card, allowed):
    while True:
        action = input(f"Your hand {hand} = {hand_value(hand)}. {'/'.join(allowed)}? ")
        action = action.strip().lower()
        if action in allowed:
            return action
        print("Invalid action.")


def ask_bet(money):
    """Renvoie la mise choisie, ou 0 pour quitter."""
    while True:
        answer = input(f"You have {money}. Your bet (0 to quit)? ").strip()
        try:
            bet = int(answer)
        except ValueError:
            print("Enter a whole number.")
            continue
        if 0 <= bet <= money:
            return bet
        print("Invalid bet.")


def play_hand(index, deck, bet, account, table, can_split=True):
    """Générateur : à chaque décision, il produit (main, actions permises)
    et attend l'action. Renvoie une liste de (main, mise)."""
    hand = table["hands"][index]["cards"]

    while hand_value(hand) < 21:
        allowed = ["hit", "stay"]
        # double et split coûtent une mise de plus : il faut pouvoir la payer
        if len(hand) == 2 and account["money"] >= bet:
            allowed.append("double")
            if can_split and hand[0] == hand[1]:
                allowed.append("split")

        table["active"] = index
        action = yield hand, allowed
        if action not in allowed:
            raise ValueError(f"Invalid action: {action!r}")

        if action == "stay":
            break
        if action == "split":
            account["money"] -= bet
            first, second = hand
            table["hands"][index:index + 1] = [
                {"cards": [first], "stake": bet},
                {"cards": [second], "stake": bet},
            ]
            results = []
            for i in (index, index + 1):
                table["hands"][i]["cards"].append(pick_a_card(deck))
                results += yield from play_hand(i, deck, bet, account, table,
                                                can_split=False)
            return results

        if action == "double":
            account["money"] -= bet
            table["hands"][index]["stake"] = 2 * bet

        hand.append(pick_a_card(deck))
        if action == "double":
            break

    return [(hand, table["hands"][index]["stake"])]


def play_dealer(hand, deck):
    while hand_value(hand) < 17:      # le croupier reste sur tous les 17
        hand.append(pick_a_card(deck))
    return hand


def compare(player_hand, dealer_hand):
    """1 = gagné, 0 = égalité, -1 = perdu."""
    p, d = hand_value(player_hand), hand_value(dealer_hand)
    if p > 21:
        return -1
    if d > 21 or p > d:
        return 1
    if p < d:
        return -1
    return 0


def is_blackjack(hand):
    return len(hand) == 2 and hand_value(hand) == 21


def round_steps(deck, bet, account, table):
    """Les règles d'une manche, sans input() ni print().

    table est un dict rempli au fil de la manche (utile pour l'affichage).
    Met à jour account["money"].
    """
    account["money"] -= bet          # la mise est posée sur la table

    player_hand = [pick_a_card(deck), pick_a_card(deck)]
    dealer_hand = [pick_a_card(deck), pick_a_card(deck)]
    table.update(dealer=dealer_hand, active=0,
                 hands=[{"cards": player_hand, "stake": bet}])

    # Blackjack naturel : la manche s'arrête tout de suite
    if is_blackjack(player_hand) or is_blackjack(dealer_hand):
        if is_blackjack(player_hand) and is_blackjack(dealer_hand):
            account["money"] += bet          # égalité : mise rendue
        elif is_blackjack(player_hand):
            account["money"] += bet * 2.5    # mise + gain payé 3:2
        return

    results = yield from play_hand(0, deck, bet, account, table)

    # Le croupier ne tire que s'il reste une main non brûlée
    if any(hand_value(h) <= 21 for h, _ in results):
        play_dealer(dealer_hand, deck)

    # gagné : 2 x mise, égalité : 1 x mise, perdu : rien
    for hand, stake in results:
        account["money"] += stake * (1 + compare(hand, dealer_hand))


def game(deck, bet, account, decide=ask_action, verbose=True):
    """Joue une manche. decide(main, carte_croupier, actions) -> action.
    C'est ici qu'on branche un joueur humain ou un modèle."""
    table = {}
    steps = round_steps(deck, bet, account, table)
    try:
        hand, allowed = next(steps)
        while True:
            dealer_card = table["dealer"][0]
            if verbose:
                print("Dealer shows:", dealer_card)
            action = decide(list(hand), dealer_card, list(allowed))
            hand, allowed = steps.send(action)
    except StopIteration:
        pass
    if verbose:
        for h in table["hands"]:
            print("You:", h["cards"], "=", hand_value(h["cards"]))
        print("Dealer:", table["dealer"], "=", hand_value(table["dealer"]))


def main(starting_money=100, number=1):
    account = {"money": starting_money}
    deck = build_deck(number)          # créé une seule fois, avant la boucle

    while account["money"] >= 1:
        bet = ask_bet(account["money"])
        if bet == 0:
            break
        reset_if_needed(deck, number)  # uniquement entre deux manches
        before = account["money"]
        game(deck, bet, account)
        print("Round result:", account["money"] - before)
        print("Cards left:", len(deck))

    print("You leave with", account["money"])


if __name__ == "__main__":
    main()
