# AI Cart · Od vlastního mozku k závodu

[English](STUDENT_GUIDE.en.md) · [Instalace a pravidla](README.md) · [Rozhraní mozku](AGENT_INTERFACE.md) · [Krátký tahák](students/README.md)

Vaším cílem je navrhnout řízení závodního auta. O tom, zda budete používat pravidla, neuronovou síť, vlastní algoritmus nebo jejich kombinaci, rozhodujete vy. Hra vám poskytuje auto, trať, měření vzdáleností, výběr rodičů a společné vyhodnocení závodu.

**Na konci odevzdáte právě dva soubory.** Jeden soubor Pythonu obsahuje váš kód, druhý obsahuje vybranou sadu naučených parametrů. Oba musí fungovat i v čisté kopii hry bez vašich pracovních souborů.

## 1. První spuštění

Podle [instalačního návodu](README.md#spuštění) připravte Python, `pygame-ce` a NumPy. V kódu ponechte `import pygame`. Do stejného prostředí už balíček `pygame` nepřidávejte. Příště stačí ve složce s `main.py` spustit jeden příkaz.

- macOS a Linux · `.venv/bin/python main.py`
- Windows v PowerShellu · `.\.venv\Scripts\python.exe main.py`

V menu se pohybujte šipkami, potvrďte Enterem nebo klikněte na položku. Esc se vrací do menu a v menu ukončí aplikaci.

Vyzkoušejte **Hraj** na mapě `DefaultRace`. Šipky nahoru a dolů ovládají plyn a brzdu, doleva a doprava zatáčení. Ze startu vyjeďte doleva. Všimněte si, jak daleko před zatáčkou musíte zpomalit. Po nárazu do zdi nebo výjezdu mimo mapu auto zastaví. Klávesou **R** ho kdykoli vrátíte na start, i během jízdy. Do menu se z ruční jízdy vrátíte klávesou **Esc** nebo **Backspace**.

### První jízda s lineárním mozkem

Hra obsahuje šablonu `AIbrain_TeamName` a funkční `AIbrain_linear`. Oba začínají s náhodnými parametry. První soubor NPZ si vytvoříte tréninkem.

1. V menu zadejte do pole **Agent** hodnotu `AIbrain_linear`, do **Mapa** napište `DefaultRace` a zvolte **Trénuj**.
2. Do **Uložit jako** napište `moje_vahy`, ostatní pole nechte prázdná. Stiskněte **START** a počkejte na konec třetí generace.
3. Ve složce `students/saves/` najdete `moje_vahy.npz`. Pokud už jméno existovalo, použijte v dalším kroku skutečný název nového souboru.
4. Přes **Esc** se vraťte do menu a otevřete **Benchmark**. Vymažte celé pole **Soupiska** včetně `trida`. Do **Ručně** napište `AIbrain_linear:moje_vahy.npz`. Stiskněte **KONTROLA** a po úspěšné kontrole **START**.

Krátký trénink ověří, že umíte uložit a znovu načíst vlastní váhy. Auto může ještě stát nebo narazit. V oddílu 4 si můžete vyzkoušet kratší závod na sousední políčko.

### Kopírování a vkládání textu

Až podle oddílu 4 uložíte model, zkopírujte si ze složky `students/saves/` jeho název, například `pokus_07.npz`. Vyberte odpovídající třídu. V tréninku klikněte do **Načíst z** (`load_from`), vložte samotný název souboru bez cesty a stiskněte **LOAD**. Do pole **Agent** v menu patří název třídy, například `MujMozek` bez přípony `.py`.

| Co chcete udělat | Mac | Windows a Linux |
|---|---|---|
| Označit celý obsah pole | ⌘A | Ctrl+A |
| Označit část textu | Shift + ← nebo → | Shift + ← nebo → |
| Zkopírovat výběr do schránky | ⌘C | Ctrl+C |
| Vložit text na místo kurzoru | ⌘V | Ctrl+V nebo Shift+Insert |
| Nahradit celý obsah pole | ⌘A, potom ⌘V | Ctrl+A, potom Ctrl+V |

Název můžete zkopírovat i přímo ve hře. Až tlačítkem **SAVE BEST** uložíte model, klikněte do pole **Uložit jako** a označte celý název. Zvýrazněný text zkopírujte do schránky. V poli **Načíst z** označte původní obsah a vložte zkopírovaný název.

V tréninku takto zkopírujete i šedě zobrazené číslo nebo název souboru. Popisky „Jméno modelu“ a „Automatický název“ se nekopírují. Pokud nic neoznačíte, kopírování ponechá obsah schránky beze změny.

Stejné zkratky fungují i v číselných polích. Označenou část nahradíte vložením nebo psaním. Pole jsou jednořádková. Z delšího textu se vloží první neprázdný řádek. Názvy modelů mohou obsahovat mezery i diakritiku. Do pole času lze vložit třeba `2,5`. Po změně soupisky nebo nastavení v benchmarku zopakujte **KONTROLU**.

## 2. Vlastní soubor a třída

Nejprve si otevřete [šablonu AIbrain_TeamName](Brain_template/AIbrain_TeamName.py). V metodě `decide` střídá dvě sady povelů bez ohledu na senzory. Potom se podívejte na první projekt [AIbrain_linear](students/agents/AIbrain_linear.py). Jeho `decide` převádí devět naměřených vzdáleností na čtyři povely pomocí vah `W` a posunů `b`. Před vytvořením vlastního souboru hru ukončete.

1. Zkopírujte `Brain_template/AIbrain_TeamName.py` do `students/agents/MujMozek.py`. V kopii nahraďte `AIbrain_TeamName` slovem `MujMozek` v názvu třídy i ve volání konstruktoru na konci souboru. Ponechte soubor `__init__.py` na místě.
2. V tomto příkladu se musí třída jmenovat `MujMozek` a jít vytvořit voláním `MujMozek()`. Zvolíte-li jiný název, upravte zároveň název souboru a v dalších krocích používejte místo `MujMozek` své jméno třídy. Předpona `AIbrain_` je volitelná.
3. Po přidání nebo změně zdrojového kódu hru restartujte. Do horního pole **Agent** napište `MujMozek` bez přípony. Do pole **Mapa** napište `DefaultRace`. Vyberte **Trénuj**.
4. Výchozí `AIbrain_linear` se nabízí automaticky, pokud je dostupný. Při shodě názvů má v tréninku přednost třída v `students/agents/`. Chybné řešení hra automaticky nenahradí vzorem.

Nejdřív si můžete vyzkoušet kopii šablony. Pak v `decide` napište vlastní řízení. Upravte i dědičné parametry, mutace a hodnocení podle svého návrhu. Můžete vyjít také z lineárního mozku nebo napsat celý mozek sami. Vlastní soubory udržujte v `students/`. K experimentování stačí `agents/`, `saves/`, `maps/` a `results/`.

### Co dostává mozek

V každém kroku nejprve dostane `passcardata(x, y, speed)`. Souřadnice středu auta jsou v pixelech, rychlost v pixelech za sekundu simulace. Potom `decide(data)` dostane devět vzdáleností od překážek v dlaždicích. Při prvním rozhodnutí jsou všechny vzdálenosti nulové. Hra poprvé změří vzdálenosti na konci prvního kroku, i když auto stojí. Úhly paprsků jsou `[-90, -45, -20, -5, 0, 5, 20, 45, 90]` stupňů vůči směru jízdy.

Z návratové hodnoty čte auto první čtyři konečná čísla v pořadí **plyn, brzda, doleva, doprava**. Hodnota větší než 0,5 zapne akci. Další výstupy lze přidat. Po pohybu hra zavolá `calculate_score(distance, time, no)`. V tréninku vybírá vyšší `score`. Ujistěte se, že nastavené skóre odměňuje jízdu, kterou chcete naučit. Samotná ujetá vzdálenost může například odměnit i kroužení.

Kromě těchto metod zachovejte `store`, `get_parameters`, `set_parameters`, `mutate` a `getscore` a atributy `NAME` a `score`. [Rozhraní mozku](AGENT_INTERFACE.md) popisuje jednotlivé metody i přenos parametrů do další generace. Typové anotace a dědění ze společné třídy jsou volitelné.

## 3. Trénink vlastního mozku

V tréninku s vybraným mozkem `MujMozek` napište do pole **Uložit jako** název `pokus_07`. Ostatní pole nechte prázdná a zvolte **START**. Vznikne deset aut. Z každé dokončené generace kromě poslední přejdou tři nejlepší rodiče a vznikne sedm potomků s voláním `mutate()`. Po třetí generaci se běh ukončí. Pro krátký test stačí výchozích pět sekund simulace na generaci. Na trénink průjezdu celou tratí nastavte delší čas.

| Barva auta v režimu **Trénuj** | Co se děje |
|---|---|
| **Zelená** | Auto se rozjíždí, jede nebo krátce stojí. |
| **Oranžová** | Auto stojí nepřetržitě alespoň sekundu simulace. Pauza se nepočítá. Mozek dál rozhoduje a při rozjezdu auto opět zezelená. |
| **Červená** | Auto narazilo do mantinelu a jeho jízda skončila. |
| **Šedá** | Auto projelo bránou v protisměru nebo opustilo mapu. Jeho jízda skončila. |

**Aktivní celkem** zahrnuje zelená i oranžová auta. Když se auta překrývají, hra vykreslí jedoucí vůz navrchu. Počty vedle barevných značek zahrnují i zakrytá auta. Barvy nemění vstupy mozku, skóre ani ukládané parametry v NPZ.

| Pole | Výchozí hodnota | K čemu slouží |
|---|---|---|
| Počet aut | 10 | Velikost jedné generace. |
| Generace | 3 | Celkový počet včetně první populace. |
| Postupuje | 3 | Počet rodičů od 1 do počtu aut. Při stálé velikosti populace a postupu všech aut nevzniknou mutovaní potomci. |
| Čas v s | 5 | Kladný časový limit jedné generace v sekundách simulace. Lze psát `2,5` i `2.5`. |
| Uložit jako · `save_as` | automaticky | Jméno výstupu v `students/saves/`. |
| Načíst z · `load_from` | poslední uložení této třídy v tomto spuštění | Pro první načtení z disku napište přesný název modelu. |

Zadané počty hra upraví alespoň na 1. Při malé populaci nechá výchozí nastavení místo alespoň jednomu potomkovi, pokud jsou auta alespoň dvě. Při zvětšení populace přes **RELOAD SET** může postoupit nejvýše tolik rodičů, kolik bylo aut v předchozí generaci. Zbytek doplní potomci s mutací. Počty zadávejte v celých číslech.

| Tlačítko | Účinek |
|---|---|
| **START** | Založí nový trénink s novými instancemi. Rozběhnutý pokus tím nahradíte. |
| **PAUSE / RESUME** | Pozastaví běh a obnoví ho na stejném místě. |
| **NEXT GEN** | Ukončí současnou generaci. Na poslední dokončí trénink. |
| **RELOAD SET** | Zapíše končící generaci s dosavadním nastavením. Pro další převezme nový počet aut, rodičů, čas a názvy souborů. Celkový počet generací se nemění. Z disku se žádné váhy nenačtou. |
| **SAVE** | Uloží vítěze aktuální generace v okamžiku stisku. |
| **SAVE BEST** | Uloží nejlepší výsledek ze všech dosud dokončených generací běhu. |
| **LOAD** | Ověří vybraný model a spustí z něj nový běh. První auto dostane uložené parametry, ostatní mají navíc mutaci. |
| **RESET** | Vymaže běžící pokus a rekord v paměti. Soubory na disku zachová. |

Před odchodem do menu si vybraný model uložte. Při dalším otevření tréninku se rozpracovaný běh vymaže.

Každé auto další generace vznikne znovu. Do `get_parameters()` vložte vše, co má potomek zdědit, například i velikost mutace. Krátkodobou paměť jízdy obvykle vynulujete v konstruktoru. Ve vlastním `mutate()` rozhodujete o tom, co a jak se změní.

### Tempo tréninku

Při vstupu do **Trénuj** je nastaveno **1×**. Tempo můžete měnit za jízdy i v pauze bez restartu generace. Vybraná hodnota zůstává i po **RESET**, **START** a **LOAD**, dokud neopustíte trénink. Ostatní režimy hry mají vlastní časování.

| Tempo | Kdy ho zvolit |
|---|---|
| **0,5×** | Zpomalte jízdu na polovinu, když sledujete reakci auta v zatáčce. |
| **1×** | Výchozí volba pro sledování jízdy v reálném čase. |
| **2×** a **4×** | Hra mezi snímky spočítá až dva nebo čtyři samostatné kroky. |
| **MAX** | Hra počítá bez čekání na další snímek a méně často překresluje obraz. |

**Skutečné tempo** udává, kolik sekund simulace připadá na sekundu skutečného času. Ukazatel vychází přibližně z poslední sekundy jízdy. Při velkém počtu aut může klesnout pod zvolené tempo. Když část aut narazí, počítač má méně práce a tempo může opět stoupnout. Hra zpoždění nedohání. Pro plynulejší ukázku zkuste snížit **Počet aut**.

**Čas v s** určuje délku simulace. Při limitu 45 s auto, které vydrží do konce, provede 2 025 rozhodnutí při každém tempu. Pokud chcete dříve vidět výsledek celé generace, použijte **MAX**. Tlačítko **NEXT GEN** by její hodnocení ukončilo předčasně.

### Trénink přes více kol

1. Až si podle oddílu 4 uložíte vlastní model `pokus_07.npz`, vyberte v menu `MujMozek` a mapu `DefaultRace`.
2. V **Trénuj** nastavte **Počet aut** na 1, **Generace** na 1, **Čas v s** na 90 a **Načíst z** na `pokus_07.npz`. Stiskněte **LOAD**. Pokud auto dokončí okruh, sledujte, jak projede zelenými šipkami a pokračuje rovnou do druhého kola.
3. Pro další trénink zvyšte počet aut a generací. Každé auto může během limitu projet více kol, pokud se udrží na trati.

Na uzavřené trati se započítá kolo až po všech kontrolních bodech a průjezdu bránou zprava doleva. Rychlost, čas, vzdálenost i paměť mozku pokračují beze změny. V protisměru brána zastaví jen dané auto. Paprsky měří skutečné stěny, zelené šipky je neovlivní. Na nehotové trati lze trénovat bez brány, místo počtu kol uvidíte pomlčku.

**Nejvíc celých kol** ukazuje nejlepší počet dokončených kol jednoho auta v aktuální generaci. Výběr rodičů se dál řídí vaším `score`. V tréninkovém CSV najdete `max_laps`, počty nárazů `crashed_count`, průjezdů opačným směrem `wrong_way_count` a výjezdů mimo mapu `out_count`.

Trénink i závod pracují v krocích 1/45 s. Poslední krok se může zkrátit podle zadaného limitu. Při **LOAD** vyjíždí první auto se zadanými vahami ze stejného místa a pod stejným úhlem jako v závodě. Další auta mají mutované váhy a náhodně posunutý start. Při **START** začíná s náhodným posunem celá populace. V dalších generacích má vítěz i noví potomci závodní start, ostatní postupující rodiče mají náhodnou odchylku. Pokud váš mozek používá náhodu, průběh jízdy se může lišit i při stejných vahách.

### Jak vyhodnotit pokus

Sledujte generaci, čas, počet jedoucích a havarovaných aut, aktuální nejlepší skóre, rekord, průměr, medián a počet generací bez zlepšení. Jestliže se nejlepší auto zlepšuje, ale medián zůstává nízký, zkuste stejný trénink s menší mutací a porovnejte průběhy.

Každý úspěšný **START** nebo **LOAD** založí samostatný CSV soubor v `students/results/training_logs/`. Každá dokončená generace má jeden řádek. U tří generací jsou interní indexy 0, 1, 2 a počty dokončených generací 1, 2, 3. Pokud máte Matplotlib, vzniká v `students/results/training_plots/` i PNG po každých pěti generacích a při dokončení. Interval určuje `TRAINING_PLOT_EVERY` v `constants.py`. Nula grafy vypíná.

## 4. Výběr modelu a zkouška odevzdání

Po doběhu tréninku `MujMozek` se vítěz poslední generace automaticky uloží do `students/saves/pokus_07.npz`, pokud je název volný. Vítěz poslední generace se může lišit od rekordmana. Chcete-li zachovat oba výsledky, vyplňte do pole **Uložit jako** (`save_as`) nové jméno a stiskněte **SAVE BEST**. V dalších krocích používáme `pokus_07.npz`. Dosaďte vždy skutečné jméno vybraného modelu.

Když pole **Uložit jako** necháte prázdné, hra vytvoří jedinečné jméno. Při kolizi automatické ukládání zvolí nové jméno. Při ručním ukládání potvrdíte přepsání existujícího souboru druhým stiskem stejného tlačítka do pěti sekund. Vždy si přečtěte skutečné jméno výstupu.

1. Restartujte hru, do **Agent** napište `MujMozek` a vyberte **Trénuj**. Do `load_from` napište `pokus_07` nebo `pokus_07.npz`. Stiskněte **LOAD**. Při selhání zůstává předchozí běh včetně pauzy a logu zachován.
2. Sledujte jízdu a stiskněte **NEXT GEN**. Ověřte přechod do druhé generace. Pro závod zvolte původní soubor, který jste chtěli odevzdat. Další trénink vytváří další výsledky.
3. Stiskněte **Esc** a otevřete **Benchmark**. Smažte obsah pole **Soupiska**, do pole **Ručně** napište `MujMozek:pokus_07.npz` a stiskněte **KONTROLA → START**. V benchmarku je přípona `.npz` povinná. Pro vlastní řešení dosaďte svá jména.
4. Předejte dvojici, kterou jste právě vyzkoušeli. Soupisku a startovní čísla připraví vyučující.

**Krátký závod na `DefaultRace`.** Stav `CRASH` znamená náraz a `TIMEOUT` vypršení časového limitu. Pro kratší závod přepněte tlačítkem **OKRUH** na **POLÍČKO**, nastavte **Cíl · řádek** na `8` a **Sloupec** na `3` a zopakujte **KONTROLA → START**. Cíl je o jedno pole vlevo od startu. Po dojezdu uvidíte v CSV stav `FINISHED`.

### Jak odevzdat oba soubory

Na workshopu odevzdejte za tým do repozitáře [AI_Cart_Submissions](https://github.com/karelsafr/AI_Cart_Submissions) **nejpozději v 16:30** jeden soubor `.py` a jeden odpovídající `.npz`. Před odevzdáním je vyzkoušejte společně.

Například tým `Novak` vybere `students/agents/MujMozek.py` a `students/saves/pokus_07.npz`. Vyučující je pro závod uloží do této místní složky.

```text
Novak/
├── MujMozek.py
└── pokus_07.npz
```

- **Kód.** V `MujMozek.py` musí být třída `MujMozek`. Při přejmenování souboru změňte i název třídy a volání konstruktoru.
- **Koeficienty.** Soubor `pokus_07.npz` se může jmenovat libovolně. Musí obsahovat parametry pro váš mozek. Přiložte jen jeden vyzkoušený model. Váhy `moje_vahy.npz` z oddílu 1 patří k `AIbrain_linear`.
- **Spárování.** Vyučující umístí dvojici do `students/submissions/Novak/`. V režimu **TŘÍDA** hra spojí jediný `.py` s jediným `.npz` přímo v této složce. Jiný tým může mít ve své složce zcela stejné názvy souborů. Dva modely, chybějící soubor nebo vnoření do `Novak/Novak/` znemožní automatické spárování.

Hru, logy ani soupisku nepřikládejte. Takto budou vypadat soubory u vyučujícího po přijetí vašeho týmu a týmu `Svoboda`.

```text
students/submissions/
├── Novak/
│   ├── MujMozek.py
│   └── pokus_07.npz
└── Svoboda/
    ├── Auto.py
    └── vitez.npz
```

**Vlastní formát vah.** Jména klíčů, tvary matic i počet vrstev si zvolte sami. Výchozí `set_parameters` čte otevřený NPZ, který se po návratu zavře. Potřebná data si zkopírujte do paměti. Vyžadujete-li slovník, nastavte ve třídě `PARAMETER_FORMAT = "dict"`. Používejte hodnoty čitelné bez pickle. Chybnou strukturu odmítněte vysvětlující výjimkou. Jízda na náhodných vahách po chybě načtení by zkreslila výsledek.

## 5. Závod a souboj

**Benchmark** je společná jízda celé třídy. Vyučující pro každý tým připraví místní složku `students/submissions/<tým>/`. Název souboru s koeficienty i třídy se proto u různých týmů může shodovat. Vlastní `NAME` můžete měnit při evoluci. Ve výsledcích se používá stálé označení týmu ze složky nebo ze soupisky.

- **TŘÍDA** nastaví v poli **Soupiska** hodnotu `trida`. Hra očekává pro každý tým samostatnou složku v `students/submissions/`. Oba soubory patří dovnitř složky týmu. V čerstvé kopii je tam jen návod, takže první soupiska je prázdná.
- Chcete-li porovnat oba své uložené modely, smažte obsah pole **Soupiska** a do **Ručně** vložte `AIbrain_linear:moje_vahy.npz|MujMozek:pokus_07.npz`.
- Vlastní seznam uložte například jako `students/finale.yaml` a do pole **Soupiska** napište `finale.yaml`. [Příklad YAML](students/README.md#vlastní-soupiska-a-duel) ukazuje i volbu konkrétního modelu. Pro ruční seznam pole **Soupiska** vymažte. Více dvojic oddělte znakem `|` nebo `;`. V ručním seznamu slouží název třídy jako jméno týmu. Pro dvě verze stejné třídy použijte YAML s odlišnými jmény `team` a různými modely. Chybný soubor se nenahradí jiným seznamem.
- **KONTROLA** ověřuje každou dvojici samostatně. Klikněte na řádek pro detail. Po opravě kontrolu zopakujte. **START** spouští ověřenou soupisku, **VYNECHAT + START** výslovně vynechá chybné dvojice a ponechá je ve výsledcích.
- V režimu **OKRUH** na `DefaultRace` jeďte ze startu (8, 4) doleva a projeďte postupně 47 dlaždic až do (8, 5). Přímý návrat do sousedního cíle nestačí. Tlačítko **OKRUH** přepíná na **POLÍČKO** pro úlohu dojet na zvolené místo. Souřadnice zapisujeme jako (řádek, sloupec) a počítáme od nuly. Výchozí limit je 50 s. **NAČÍST** znovu ověří trať a cíl.
- Všechna auta mají stejnou startovní polohu, neblokují se a fyzika používá krok 1/45 s. Paměť i učení během jedné jízdy jsou možné. Každou jízdu zahajuje auto s původními koeficienty. O pořadí rozhoduje čas platného dojezdu. Přesná shoda znamená společné místo. U aut, která nedojela, najdete důvod ukončení jízdy a prázdné pole s umístěním.
- Po stisknutí tlačítka **KONTROLA** si najděte startovní číslo svého týmu. Čísla všech aut uvidíte až do zobrazení výsledků, i když některá auta zastaví. Na společném startu jsou čísla vedle sebe. Jak se auta rozjedou, spojnice ukazují, ke kterému autu číslo patří. Kolečkem nebo **PgUp / PgDn** během závodu měníte jen seznam týmů a jejich postup vpravo.
- CSV ve `students/results/` obsahuje všechny týmy. Sloupec `benchmark_order` je startovní číslo, `rank` je umístění. Sloupec `source` označuje původ dvojice, tedy `local` pro místní soubory a `submissions` pro týmy. [Přehled stavů](README.md#pravidla-a-výsledky) vysvětluje i příčiny nedojetí.

**Souboj** je pro dvě auta. Nejprve zvolte v benchmarku soupisku a vraťte se přes Esc. V souboji zvolte dvě dvojice šipkami `<` a `>` nebo vyplňte jména tříd a souborů `.npz` ručně. Pokud se jména souborů u týmů shodují, vyberte tým šipkami. Zvolte trať a limit, pak **LOAD MAP → START DUEL**. Po průjezdu celého okruhu je třeba překročit zelenou čáru zprava doleva. Přejezd červené čáry v opačném směru ukončí jízdu. Pokud nedojede ani jedno auto, souboj nemá vítěze.

## 6. Vlastní trať

V položce **Mapa** měňte dlaždice opakovaným kliknutím. Editor chrání start `road_dirt42` na (8, 4). Mapa má 10 × 10 polí. Tečku nebo prázdnou buňku CSV hra čte jako trávu. Pro okruh propojte všechny navazující strany silnice od startu doleva až zpět zprava.

**Save map** ukládá do `students/maps/`. Použijte název s `.csv` nebo bez přípony, bez cesty. Dalším stiskem **Přepsat?** potvrdíte přepis existující mapy. **Load** načte trať. **RESET** vrátí prázdnou mapu `DefaultReset`. Výchozí mapu ukládejte pod vlastním jménem. Ověřte trať ruční jízdou a v benchmarku. V obou případech zadejte název uložené mapy. Návaznost celého okruhu zkontroluje **Benchmark** v režimu **OKRUH** po stisku **NAČÍST**.

**Jak číst zábrany.** Červený pruh ukazuje slepý konec. Jedna dlaždice vede do místa, kam sousední dlaždice nevede. Změňte jednu z nich. Oranžový pruh ukazuje otevřený výjezd mimo mapu. Pro uzavřený okruh otočte trať zpět do plochy. Při každém kliknutí se náhled aktualizuje.

## 7. Když něco nefunguje

| Co vidíte | Co ověřit |
|---|---|
| Hra nenajde třídu | Umístění v `students/agents/`, stejná velikost písmen v názvu souboru a třídy, restart, dostupnost importů, všech osm metod. |
| Model nejde načíst | Ověřte výběr třídy, soubor v `students/saves/`, klíče a tvary polí. I při stejném názvu souboru může každý mozek očekávat jiné koeficienty. |
| Auta se po generaci nemění | Počet postupujících, `mutate` a přenos aktualizovaných hodnot přes `get_parameters`. |
| Trénink funguje, soutěž hlásí chybu | Mozek musí fungovat bez dalších vlastních souborů. V procesu má svou dvojici, `constants.py`, `core.parameters` a dostupné knihovny. Nepoužívejte zápis na disk, síť ani interaktivní vstup. Testovací proces běží zvlášť. Na přípravu má 15 s, na jednotlivou odpověď za jízdy 1 s. |
| Prázdná soupiska | **TŘÍDA** čeká na odevzdané týmy. Pro místní dvojici vymažte **Soupisku** a po prvním tréninku zadejte do **Ručně** `AIbrain_linear:moje_vahy.npz`. |
| Mapa se nenačte | Ověřte název, rozměry a jediný start na (8, 4). Jestliže selže až kontrola okruhu, ověřte návaznost silnice a cíl (8, 5). Na `DefaultReset` není hotový okruh. |

Podpisy metod najdete v [AgentProtocol](core/protocols.py). Zvuk je ve výchozím nastavení vypnutý pro snazší spuštění ve třídě.
