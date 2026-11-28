from random import randrange, choice

ACE = 11
CARDS = [2, 3, 4, 5, 6, 7, 8, 9, 10, 10, 10, 10, ACE]  # J, Q, K valent 10


def build_deck(number):
    return CARDS * 4 * number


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


def ask_action(hand, allowed):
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


def play_hand(hand, deck, bet, account, can_split=True):
    """Renvoie une liste de (main, mise) : deux éléments en cas de split."""
    while hand_value(hand) < 21:
        allowed = ["hit", "stay"]
        # double et split coûtent une mise de plus : il faut pouvoir la payer
        if len(hand) == 2 and account["money"] >= bet:
            allowed.append("double")
            if can_split and hand[0] == hand[1]:
                allowed.append("split")

        action = ask_action(hand, allowed)

        if action == "stay":
            break
        if action == "split":
            account["money"] -= bet
            results = []
            for card in hand:
                new_hand = [card, pick_a_card(deck)]
                results += play_hand(new_hand, deck, bet, account, can_split=False)
            return results

        if action == "double":
            account["money"] -= bet

        card = pick_a_card(deck)
        hand.append(card)
        print("You were dealt a", card)
        if action == "double":
            print("Final hand:", hand, "=", hand_value(hand))
            return [(hand, 2 * bet)]

    print("Final hand:", hand, "=", hand_value(hand))
    return [(hand, bet)]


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


def game(deck, bet, account):
    """Joue une manche et met à jour account["money"]."""
    account["money"] -= bet          # la mise est posée sur la table

    player_hand = [pick_a_card(deck), pick_a_card(deck)]
    dealer_hand = [pick_a_card(deck), pick_a_card(deck)]
    print("Dealer shows:", dealer_hand[0])

    # Blackjack naturel : la manche s'arrête tout de suite
    if is_blackjack(player_hand) or is_blackjack(dealer_hand):
        print("You:", player_hand, "Dealer:", dealer_hand)
        if is_blackjack(player_hand) and is_blackjack(dealer_hand):
            account["money"] += bet          # égalité : mise rendue
        elif is_blackjack(player_hand):
            account["money"] += bet * 2.5    # mise + gain payé 3:2
        return

    results = play_hand(player_hand, deck, bet, account)

    # Le croupier ne tire que s'il reste une main non brûlée
    if any(hand_value(h) <= 21 for h, _ in results):
        play_dealer(dealer_hand, deck)
    print("Dealer:", dealer_hand, "=", hand_value(dealer_hand))

    # gagné : 2 x mise, égalité : 1 x mise, perdu : rien
    for hand, stake in results:
        account["money"] += stake * (1 + compare(hand, dealer_hand))


def main(starting_money=100, number=4):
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