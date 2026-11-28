"""Interface graphique. Les règles sont uniquement dans blackjack.py."""
from pathlib import Path
import pygame

import blackjack as bj

START_MONEY, DECKS = 100, 1
W, H = 1100, 760
CW, CH = 100, 140                       # taille d'une carte à l'écran
SHOE = (W - 150, 60)                    # position du sabot
# animations, en millisecondes
PLAYER_TIME, PLAYER_GAP = 300, 220      # durée du glissement, écart entre cartes
DEALER_TIME, DEALER_PAUSE = 650, 450    # le croupier : plus lent, avec une pause
FLIP_PAUSE = 700                        # attente avant de retourner une carte
ASSETS = Path(__file__).parent / "assets"
WHITE, GOLD, DARK = (245, 245, 240), (230, 190, 80), (8, 55, 34)
# "double_hidden" n'existe que dans l'interface : pour les règles, c'est "double"
LABELS = {"hit": "Tirer (H)", "stay": "Rester (S)", "double": "Doubler (D)",
          "double_hidden": "Double caché (F)", "split": "Séparer (P)"}
KEYS = {pygame.K_h: "hit", pygame.K_s: "stay", pygame.K_d: "double",
        pygame.K_f: "double_hidden", pygame.K_p: "split"}


def money_text(x):
    return f"{x:g}"


class App:
    def __init__(self):
        pygame.mixer.pre_init(44100, -16, 1, 512)   # petit tampon : peu de retard
        pygame.init()
        pygame.display.set_caption("Blackjack")
        self.screen = pygame.display.set_mode((W, H))
        self.clock = pygame.time.Clock()
        self.fonts = {n: pygame.font.Font(None, n) for n in (24, 30, 44)}
        self.cards = {p.stem: pygame.transform.smoothscale(
                          pygame.image.load(p).convert_alpha(), (CW, CH))
                      for p in (ASSETS / "cards").glob("*.png")}
        self.chips = {int(p.stem): pygame.image.load(p).convert_alpha()
                      for p in (ASSETS / "chips").glob("*.png")}
        self.muted = False
        try:
            pygame.mixer.init()
            self.sounds = {p.stem: pygame.mixer.Sound(str(p))
                           for p in (ASSETS / "sounds").glob("*.wav")}
            print(f"Audio actif : {len(self.sounds)} sons chargés")
        except pygame.error as error:               # pas de sortie audio
            self.sounds = {}
            print("Audio désactivé :", error)
        self.restart()

    def restart(self):
        self.account = {"money": START_MONEY}
        self.deck = bj.build_deck(DECKS)
        self.table = {}
        self.steps = None               # la manche en cours (générateur)
        self.allowed = []
        self.bet = 0                    # mise en préparation
        self.last_bet = 0
        self.message = "Choisis ta mise avec les jetons"
        self.shown_money = START_MONEY
        self.reset_animations()

    def reset_animations(self):
        self.anim = {}                  # id(carte) -> [départ, durée, son joué]
        self.next_start = 0             # départ au plus tôt de la prochaine carte
        self.busy_until = 0             # fin de toutes les animations
        self.flips = {}                 # id(carte cachée) -> [instant, son joué]
        self.face_down = set()          # id des cartes doublées face cachée

    def play(self, name):
        if not self.muted and name in self.sounds:
            self.sounds[name].play()

    # ---------- déroulement (tout passe par bj.round_steps) ----------

    def deal(self):
        if self.steps or not 1 <= self.bet <= self.account["money"]:
            return
        before = len(self.deck)
        bj.reset_if_needed(self.deck, DECKS)
        shuffled = len(self.deck) > before
        self.money_before = self.account["money"]
        self.last_bet = self.bet
        self.table = {}
        self.reset_animations()
        if shuffled:
            self.play("shuffle")
            self.next_start = pygame.time.get_ticks() + 700
            self.busy_until = self.next_start
        self.steps = bj.round_steps(self.deck, self.bet, self.account, self.table)
        self.message = "Nouveau paquet !" if shuffled else ""
        self.advance(None)

    def advance(self, action):
        if action == "double_hidden":
            hand = self.table["hands"][self.table["active"]]["cards"]
            before = len(hand)
            action = "double"
        else:
            hand = None
        # argent affiché tant que les dernières cartes ne sont pas arrivées
        self.shown_money = (self.account["money"] if action else
                            self.money_before - self.last_bet)
        try:
            _, self.allowed = self.steps.send(action)
        except StopIteration:
            finished = True
        else:
            finished = False
        if hand is not None and len(hand) > before:
            self.face_down.add(id(hand[-1]))
        if finished:
            self.finish()

    def finish(self):
        self.steps, self.allowed = None, []
        net = self.account["money"] - self.money_before
        if net > 0:
            self.message = f"Gagné : +{money_text(net)}"
        elif net < 0:
            self.message = f"Perdu : {money_text(net)}"
        else:
            self.message = "Égalité"
        # on repropose la dernière mise si elle est encore payable
        self.bet = self.last_bet if self.last_bet <= self.account["money"] else 0

    # ---------- boutons ----------

    def animating(self):
        return pygame.time.get_ticks() < self.busy_until

    def buttons(self):
        """Liste de (rect, texte ou valeur de jeton, fonction, actif)."""
        out, y = [], H - 70
        if self.steps:
            for i, (action, label) in enumerate(LABELS.items()):
                out.append((pygame.Rect(210 + i * 174, y, 164, 48), label,
                            lambda a=action: self.advance(a), self.can(action)))
        elif self.account["money"] < 1 and not self.animating():
            out.append((pygame.Rect(W // 2 - 90, y, 180, 48), "Recommencer",
                        self.restart, True))
        else:
            for i, value in enumerate(sorted(self.chips)):
                out.append((pygame.Rect(230 + i * 95, y - 16, 80, 80), value,
                            lambda v=value: self.add_chip(v),
                            self.bet + value <= self.account["money"]))
            out.append((pygame.Rect(630, y, 130, 48), "Effacer",
                        self.clear, self.bet > 0))
            out.append((pygame.Rect(775, y, 160, 48), "Distribuer",
                        self.deal, self.bet > 0))
        return out

    def can(self, action):
        return ("double" if action == "double_hidden" else action) in self.allowed

    def add_chip(self, value):
        if self.bet + value <= self.account["money"]:
            self.bet += value

    def clear(self):
        self.bet = 0

    def handle(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_m:
            self.muted = not self.muted
            if self.muted and self.sounds:
                pygame.mixer.stop()
            return
        if self.animating():
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for rect, _, action, enabled in self.buttons():
                if enabled and rect.collidepoint(event.pos):
                    action()
                    break
        elif event.type == pygame.KEYDOWN:
            if self.steps and event.key in KEYS and self.can(KEYS[event.key]):
                self.advance(KEYS[event.key])
            elif not self.steps and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.deal()

    # ---------- affichage ----------

    def text(self, value, pos, size=30, color=WHITE):
        img = self.fonts[size].render(str(value), True, color)
        self.screen.blit(img, img.get_rect(center=pos))

    def draw_card(self, card, x, y, hidden=False, dealer=False):
        now = pygame.time.get_ticks()
        if id(card) not in self.anim:           # nouvelle carte : elle part du sabot
            start = max(now, self.next_start + (DEALER_PAUSE if dealer else 0))
            duration = DEALER_TIME if dealer else PLAYER_TIME
            self.anim[id(card)] = [start, duration, False]
            self.next_start = start + (duration if dealer else PLAYER_GAP)
            self.busy_until = max(self.busy_until, start + duration)
        state = self.anim[id(card)]
        start, duration, played = state
        if now < start:
            return
        if not played:
            self.play("deal")
            state[2] = True
        t = min((now - start) / duration, 1)
        t = 1 - (1 - t) ** 3
        pos = (SHOE[0] + (x - SHOE[0]) * t, SHOE[1] + (y - SHOE[1]) * t)
        self.screen.blit(self.cards["back" if hidden else f"{card.rank}{card.suit}"], pos)

    def still_hidden(self, card):
        """Pour une carte à retourner en fin de manche : est-elle encore cachée ?"""
        now = pygame.time.get_ticks()
        if self.steps:
            return True
        if id(card) not in self.flips:          # on programme le retournement
            at = max(now, self.next_start) + FLIP_PAUSE
            self.flips[id(card)] = [at, False]
            self.next_start = at
            self.busy_until = max(self.busy_until, at + 400)
        state = self.flips[id(card)]
        if now < state[0]:
            return True
        if not state[1]:
            self.play("flip")
            state[1] = True
        return False

    def draw_hand(self, hand, cx, y, width, dealer=False):
        step = min(CW + 10, (width - CW) / max(len(hand) - 1, 1))
        x = cx - (CW + step * (len(hand) - 1)) / 2
        for i, card in enumerate(hand):
            if dealer and i == 1:
                # la carte cachée est retournée avant que le croupier ne tire
                self.draw_card(card, x + i * step, y, dealer=True,
                               hidden=self.hole_hidden)
                self.hole_hidden = self.still_hidden(card)
            else:
                hidden = id(card) in self.face_down and (
                    id(card) not in self.flips
                    or pygame.time.get_ticks() < self.flips[id(card)][0])
                self.draw_card(card, x + i * step, y, hidden=hidden, dealer=dealer)

    def draw(self):
        s = self.screen
        s.fill((14, 90, 55))
        pygame.draw.ellipse(s, (20, 108, 66), (40, 30, W - 80, H - 140))
        pygame.draw.ellipse(s, GOLD, (40, 30, W - 80, H - 140), 3)
        self.text("BLACKJACK PAIE 3:2  -  LE CROUPIER RESTE SUR 17",
                  (W // 2, 308), 24, GOLD)

        for k in (8, 4, 0):                     # le sabot
            s.blit(self.cards["back"], (SHOE[0] + k, SHOE[1] - k))
        self.text(f"{len(self.deck)} cartes", (SHOE[0] + CW // 2, SHOE[1] + CH + 18), 24)
        self.text("M : son coupé" if self.muted else "M : couper le son", (90, 20), 24)

        if self.table:
            playing = self.steps is not None
            dealer, hands = self.table["dealer"], self.table["hands"]
            spacing = (W - 100) / len(hands)
            # 1. les mains du joueur
            for i, h in enumerate(hands):
                cx = 50 + spacing * (i + .5)
                self.draw_hand(h["cards"], cx, 390, spacing - 40)
            # 2. le croupier : retourne sa carte, puis tire lentement
            if id(dealer[1]) in self.flips:
                self.hole_hidden = (pygame.time.get_ticks()
                                    < self.flips[id(dealer[1])][0])
            else:
                self.hole_hidden = True
            self.draw_hand(dealer, W // 2, 90, 560, dealer=True)
            # 3. en dernier, on retourne les cartes doublées face cachée
            if not playing:
                for h in hands:
                    for card in h["cards"]:
                        if id(card) in self.face_down:
                            self.still_hidden(card)

            busy = self.animating()
            for i, h in enumerate(hands):
                cx = 50 + spacing * (i + .5)
                active = playing and len(hands) > 1 and self.table["active"] == i
                secret = any(id(c) in self.face_down for c in h["cards"])
                if secret and (playing or busy):
                    seen = [c for c in h["cards"] if id(c) not in self.face_down]
                    total = f"{bj.hand_value(seen)} + ?"
                else:
                    total = str(bj.hand_value(h["cards"]))
                label = f"{total}   mise {money_text(h['stake'])}"
                if not playing and not busy:
                    result = bj.compare(h["cards"], dealer)
                    label += "   " + {1: "GAGNÉ", 0: "ÉGALITÉ", -1: "PERDU"}[result]
                # le total n'apparaît qu'une fois les cartes de la main arrivées
                now = pygame.time.get_ticks()
                if all(now >= sum(self.anim[id(c)][:2]) for c in h["cards"]):
                    self.text(label, (cx, 550), 30, GOLD if active else WHITE)
                if active:
                    pygame.draw.rect(s, GOLD, (cx - spacing / 2 + 10, 378,
                                               spacing - 20, 192), 3, border_radius=12)
            if not busy:
                shown = int(dealer[0]) if playing else bj.hand_value(dealer)
                self.text(f"Croupier : {shown}", (W // 2, 256))

        if not self.animating():
            self.text(self.message, (W // 2, 346), 44, GOLD)
            self.shown_money = self.account["money"]
        pygame.draw.rect(s, DARK, (0, H - 100, W, 100))
        self.text("ARGENT", (105, H - 74), 24, GOLD)
        money = self.account["money"] if self.steps else self.shown_money
        self.text(money_text(money), (105, H - 40), 44)
        if not self.steps:
            self.text(f"Mise : {self.bet}", (W - 85, H - 46))
            if self.account["money"] < 1 and not self.animating():
                self.text("Plus d'argent !", (W // 2, 600), 44)

        mouse = pygame.mouse.get_pos()
        for rect, label, _, enabled in self.buttons():
            enabled = enabled and not self.animating()
            if isinstance(label, int):
                img = self.chips[label]
                if not enabled:
                    img = img.copy()
                    img.set_alpha(80)
                s.blit(img, rect)
                continue
            color = (90, 105, 95)
            if enabled:
                color = (250, 214, 110) if rect.collidepoint(mouse) else GOLD
            pygame.draw.rect(s, color, rect, border_radius=10)
            self.text(label, rect.center, 30, DARK)

    def run(self):
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    return
                self.handle(event)
            self.draw()
            pygame.display.flip()
            self.clock.tick(60)


if __name__ == "__main__":
    App().run()
