# Spell-FX v1

Úpravou fx.json meníš samostatne štýly ember a rune. Unity pri štarte načíta profil. Pri vytvorení materiálu sa uloží vzhľad pre prípravu, let a neskorší zásah. Pohyb dodáva simulácia. Smer lokálnej osi +X sa zarovnáva s letom. Počas letu je postup zásahu záporný, pri hodnote 0 začína náraz a pri 1 efekt zaniká.

| Položka | Čo znamená |
|---|---|
| color, blastColor | Farba letu a nárazu v tvare #RRGGBB |
| mix, blastMix | Celé percentá 0 až 100. Nula zachová farbu kúzla, 100 ju úplne nahradí. |
| glow, trail | Percentá účinku žiary a dĺžky stopy. Trail musí byť kladné, shader ním delí. Dlhšia stopa zväčší aj plochu vykresľovania. |
| swirl, speed | Percentá vírenia a rýchlosti pohybu šumu. Speed nemení rýchlosť strely. |
| sparks, turbulence | Percentá počtu iskier a turbulencie výbuchu. 150 znamená 1,5-násobok. Počet a intenzity sú nezáporné. |

Hodnoty sú celé čísla. Pre modrý oheň zmeň v ember položky color na #248DFF, mix na 100, trail na 80 a zapni blastMix so zvolenou blastColor. Zvyšok nechaj podľa aktuálneho main. Zmena iba color pri mix 0 nebude viditeľná.

## Vlastný shader

Všetky tri .shader sú zdroje, ktoré sa skompilujú priamo v Unity pre Android a WebGL. Zmena vzorkovania, tvaru alebo farieb je možná v príslušnom programe. Pri nových include súboroch dohodni aj prenos a balenie ich závislostí s integrátorom.

- **VolumetricFire** dostáva _Noise, _Span a _Center pre objem, _Phase pre čas, stopu a útlm, _Tint, _Swirl, _Effect a _WakeStretch. _Samples je rozpočet zariadenia (20 alebo 44). Pri zmene počtu krokov skontroluj aj hranicu slučky a delenie krokom.
- **SpellBlast** dostáva vzorky výšky a energie _Field, mierku _Grid, čas _Clock, tvar _Shape, štýl _Style, farbu _Tint, šum _Noise a vzorkovanie _Samples (16 alebo 32).
- **SpellTracery** používa rovnakú geometriu zásahu, _Field, _Grid, _Clock, _Shape, _Style a _Tint. Kreslí vlnu, symboly a iskry. Vstupy siete zahŕňajú UV a semená iskier.

Ak chceš skutočne upraviť trajektóriu, dosah či poškodenie, opíš zmenu pravidiel aj zodpovedajúce očakávania pre simuláciu, server, klientov a záznam. Samotné posunutie obrazu projektilu nezmení rozhodnutie o zásahu.

## Odovzdanie a výkon

1. Otvor Spell TEST fx → Skúšobňa kúziel → prípadne Vyskúšať 3D bez kamery. Vyskúšaj Statika, Zoslať, Prelet, Zásah a Záťaž. Over blízky pohľad, terén, šikmý let, opakovanie a návrat do menu. Samostatne porovnaj oba štýly a náhľad webu.
2. Porovnaj rovnaké miesto, telefón, jas, teplotu a kvalitu. Zmeraj prvý výstrel po štarte, čas po zahriatí a súbeh striel. Urob aspoň tri opakovania základ, opakovaný základ a zmena. Zaznamenaj P95/P99 času snímky v ms, GPU, prepad na 15 FPS, pamäť a zmeny teploty.
3. Pri čisto vizuálnej zmene porovnaj z rovnakého vstupu polohu, čas zásahu a HP. Pri zmene pravidiel uveď nové očakávania a test oboch klientov so serverom. Výstraha zvýšenej záťaže nezastaví build. Pred prijatím sa porovnajú skutočné merania. Statická kontrola nedokáže zmerať výkon vlastného shaderu.
