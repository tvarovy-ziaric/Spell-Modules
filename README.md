# Spell Modules

[Mapa komunikácie](TEAM-MODULES.md) · [Fireball a shadery](FX.md) · [Hlas](VOICE.md) · [Pravidlá pre Codex](AGENTS.md)

V tomto verejnom repozitári sú upraviteľné časti hry. Hráčske dáta, jadro, kľúče, výsledné APK a web sú oddelené.

## Prvý deň

1. Prihlás sa do [Spell](https://spell.arnavigator.site/) cez Google. V profile vyber **Chcem spolupracovať** a odošli pripravenú žiadosť vlastníkovi. Uveď účet GitHub, oblasť práce a kam chceš dostávať výsledky. Pri Telegrame začni súkromnú konverzáciu s dohodnutým botom. Nikdy neposielaj heslo ani token.
2. Potrebuješ Git, Python 3.10+ a prihlásené GitHub CLI. Vytvor si na GitHube vlastný fork s názvom Spell-Modules. Ak ho ešte nemáš, môžeš použiť nasledujúci príkaz.

```sh
gh repo fork tvarovy-ziaric/Spell-Modules --clone
cd Spell-Modules
git remote -v
```

3. Skontroluj, či origin ukazuje na tvoj fork a upstream na pôvodný projekt. Otvor priečinok v Codexe. Príklad zadania pre prvú úpravu

> Vo vlastnej vetve zmeň Ember na ľadovomodrý plameň s krátkou stopou a bielym zábleskom. Skontroluj aj Rune, spusti skúšky a vyžiadaj mi APK na test v teréne.

## Ručne alebo cez LLM

```sh
git fetch upstream main
git switch -c fx/modry-plamen upstream/main
# Uprav fx.json alebo zdroj v shaders/
python validate.py
python -m unittest discover -s tests
git add fx.json
git commit -m "Ľadové svetlo Ember"
python fx.py apk
```

Rovnaký príkaz platí pre vetvu voice/moja-vyslovnost. Automat preberá z forku zapísaného u vlastníka aktuálny commit vetvy. Zostavenie čaká na zapnutý notebook, internet a dokončenie predchádzajúcich úloh. APK príde súkromne. Ak dostávaš celý priečinok, spusti z presnej vetvy `python fx.py verify CESTA`. Pre web rozbaľ web.zip, v rozbalenom adresári spusti `python -m http.server 8000 --bind 127.0.0.1` a otvor [náhľad](http://127.0.0.1:8000/).

Stav v hlavnej hre sa nemení odoslaním vetvy. Po teste otvor PR s porovnaním. Pri probléme pošli vlastníkovi súkromne názov vetvy, celé SHA a fázu, kde postup zastal. Výsledok staršej vetvy neoznač za nový.
