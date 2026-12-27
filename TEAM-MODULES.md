# Spell-Modules · spoločná dohoda pre vývojára a jeho LLM

Začni súbormi [AGENTS.md](AGENTS.md) a [README.md](README.md) v [Spell-Modules](https://github.com/tvarovy-ziaric/Spell-Modules). Zdrojové súbory modulov, vetvy aj PR sú verejné. Celá hra sa zostavuje v súkromnej pracovnej kópii na notebooku vlastníka. Výstup dostaneš cez súkromný Telegram alebo do dohodnutého priečinka. V počítači vývojára stačí Git, prihlásené GitHub CLI a Python 3.10+.

## Kto čo môže urobiť

1. Prihlás sa do [Spellu](https://spell.arnavigator.site/) cez Google. Pri prvom prihlásení dokonči registráciu. V profile vyber **Chcem spolupracovať**. Otvorí sa e-mail v tvojej poštovej aplikácii. Doplň svoj GitHub login, oblasť spolupráce a preferované doručenie, skontroluj adresáta a správu odošli. Samotné otvorenie odkazu žiadosť neodošle.
2. Vytvor si na GitHube vlastný fork [Spell-Modules](https://github.com/tvarovy-ziaric/Spell-Modules) s pôvodným názvom. Vlastník po dohode priradí overenému GitHub účtu súkromný chat na Telegrame alebo konkrétny priečinok. Google účet v hre a GitHub účet sú rozdielne identity. Pri doručení na Telegram najskôr otvor súkromnú konverzáciu s dohodnutým botom. Registrácia v hre sama nezapína automatické zostavenie.
3. **Schválený člen tímu** pracuje vo vlastnom forku `<login>/Spell-Modules` na vetve `fx/meno-uloha` alebo `voice/meno-uloha`. Príkaz `python fx.py apk` odošle vetvu a vysvetlí spôsob doručenia. Na notebooku vlastníka musí byť dostupný automat, ktorý sleduje schválené forky a zostaví zmenu bez ručného potvrdzovania každého pokusu.

- **Externý prispievateľ** vychádza z vlastného forku, spustí miestne kontroly a otvorí PR proti `main` v Spell-Modules. Neznámy fork sa zostaví až po osobitnom schválení presného SHA vlastníkom. Nový commit potrebuje nové schválenie. Súhlas na zostavenie, dohoda o doručení a súhlas so zlúčením sú tri samostatné rozhodnutia.
- **Verejne zdieľaj iba zdrojové zmeny, postup a bezpečný súhrn skúšok.** Do commitu, PR ani promptu nevkladaj heslá, prístupové údaje, súkromné odkazy, interné cesty, APK, webové výstupy, surové logy, polohu, zvuk či obraz hráčov.

## Čo sa deje pri výstrele

| Kto | Čo dostáva a čo odovzdáva | Kde končí jeho právomoc |
|---|---|---|
| Hlas · [voice/](voice/) | Slovník hry a mikrofón v telefóne → pozorovania slov, finálnej formulky a energie | Finálny výsledok vydá raz. Zvuk ostáva v zariadení. Rozpoznanie neposiela zásah. |
| Jadro hry | Pozorovania a pravidlá aktívneho setu → príprava, vypustenie alebo zrušenie | Kontroluje časovanie a platnosť povelu. Mieri podľa polohy hráča. |
| Simulácia | Príkaz a poloha → let, okamih dopadu, zásah a zmena životov (HP) | V online dueli rozhoduje server. Miestna skúšobňa slúži na náhľad. |
| FX · [fx.json](fx.json), [shaders/](shaders/) | Profil Fireballu a shadery → materiály pre Android a WebGL | Kreslia podľa pohybu vypočítaného hrou. Farba ani veľkosť plameňa nesmú meniť kolíziu, smer, čas alebo HP. |

**Príklady.** Pri zmene farby uprav aj jej miešanie s pôvodnou hodnotou. Pre iný plameň uprav `VolumetricFire.shader`, pre vzhľad dopadu `SpellBlast.shader` a `SpellTracery.shader`. Podrobnosti sú v [návode k efektom](FX.md). Pri hlase rozlišuj zvýraznenie slov v `SpellWords.java` a rozpoznanie celej formulky cez `SpellKeywords.java`. Zachovaj názvy, podpisy a formát udalostí pri zmene `SherpaVoice.java` či `LocalVoice.java`.

Zmenu fyziky, dosahu alebo zásahu dohodni aj so správcom rozhodcu. Pri potrebe vstupu z hry popíš hodnotu, jednotku, zdroj, správanie starej verzie a očakávané náklady. Každé nové používateľské obmedzenie vopred preber s vlastníkom.

## Prvý pokus člena tímu

V príkaze nahraď `LOGIN` vlastným GitHub menom. Skontroluj, že `origin` smeruje do tvojho forku a `upstream` na `tvarovy-ziaric/Spell-Modules`. Ak `upstream` chýba, pridaj ho cez `git remote add upstream https://github.com/tvarovy-ziaric/Spell-Modules.git` ešte pred `git fetch upstream`.

```sh
gh repo clone LOGIN/Spell-Modules
cd Spell-Modules
git status -sb
git remote get-url --push --all origin
git remote -v
git fetch upstream
git switch -c fx/meno-plamen upstream/main
```

Ak riešiš hlas, založ napríklad `voice/meno-vietor`. Pri ďalších pokusoch pokračuj na rovnakej vetve. Vlastné rozpracované súbory zachovaj. Po zmene samotného profilu pokračuj nasledovne.

```sh
python validate.py
python -m unittest discover -s tests
git diff -- fx.json
git add -- fx.json
git diff --cached --check
git diff --cached
git commit -m "Upraviť vzhľad plameňa Ember"
python fx.py apk
```

Pri zmene shaderov alebo hlasu pridaj namiesto ukážkového súboru skutočne upravené zdroje. Pri hlase s dostupným Android SDK a potrebným JAR spusti aj `python tests/check_voice.py`. Upozornenie na výkon samo zostavenie nezastaví. Úspešný push potvrdzuje odoslanie kódu. Na potvrdenie výsledku otvor svoj dohodnutý chat alebo priečinok. Pri doručení celej dvojice ulož `result.json`, doručený súbor `.apk` s pôvodným názvom a `web.zip` do rovnakého súkromného priečinka mimo Gitu. Na tom istom čistom commite použi `python fx.py verify CESTA_K_PRIECINKU`. Porovnaj revíziu s `git rev-parse HEAD`. Ak máš iba APK, úplná dvojica zostáva neoverená. Pri chýbajúcom výsledku skontroluj správny účet, fork, názov vetvy, SHA a dohodnutý kanál. Nepouži staršie APK ako dôkaz opravy.

Ak medzičasom pribudli zmeny v spoločnom module, na vlastnej čistej vetve spusti `git fetch upstream` a `git merge upstream/main`. Pri konflikte prečítaj obe strany a preber nejasné rozhranie so správcom. Po zmene revízie zopakuj testy, zostavenie aj skúšku. Neprepisuj zdieľanú históriu. Rozpracovaná vetva kolegu sa do tvojej APK sama nedostane.

## Čo overiť a odovzdať

1. V telefóne otvor **Skúšobňa kúziel → Vyskúšať 3D bez kamery**, ak sa ponuka zobrazí. Pri hlase otestuj **Zapnúť hlas**, správne aj náhodné vety a návrat z pozadia. Pri FX porovnaj rovnaké kúzlo v režimoch **Prelet**, **Zásah** a **Záťaž**. Over aj webový vzhľad. Zopakuj v teréne s kamerou. Na online duel potrebuješ dohodnutý skúšobný server.
2. Porovnaj pôvodnú zostavu dvakrát a kandidáta na tom istom zariadení pri rovnakej záťaži. Pri P95 je 95 % intervalov medzi snímkami kratších alebo rovných uvedenej hodnote. Sleduj aj najhoršie prepady, najmä sekundu okolo 15 FPS. Nezmerané údaje označ ako nezmerané.
3. Po skúške otvor PR z vlastnej vetvy do `tvarovy-ziaric/Spell-Modules` na `main` alebo doplň existujúci externý PR. Vlastník rozhodne o prijatí. Podrobnosti o súkromnej zostave odovzdaj iba oprávnenému integrátorovi súkromnou cestou.

```text
Modul, vetva a verejný commit
Čo sa zmenilo, reprodukovateľný príklad pred a po
Použité rozhranie a čo zostalo bez zmeny
Automatické testy a výsledok, zvlášť emulátor, web a fyzický telefón
Model telefónu, grafický profil, rovnaká scéna, časy snímok P95/P99 a teplota
Hlas – správne, chýbajúce a falošné povely, oneskorenie
FX – prvý výstrel, viac striel naraz, čitateľnosť, čas a miesto dopadu
Otvorené merania, známe chyby, ďalší krok a spôsob návratu
```

**Príklad pokynu pre Codex člena tímu**

> Prečítaj pravidlá a rozhranie modulu. Uprav vzhľad plameňa Fireballu, podľa potreby zmeň aj shader. Zachovaj herné pravidlá. Vytvor vlastnú vetvu, spusti testy a odošli ju na zostavenie. Uveď commit a kde dostanem výsledok. Keď je dostupný celý pár, over ho a daj mi miestne odkazy, číslo zostavy, návod na skúšku a popíš, čo ešte nebolo overené. Po mojom teste priprav PR bez zlúčenia.
