# AI Cart V2 · Studentská verze

Karel Šafr, PhD · [English](README.en.md) · [Návod pro studenty](STUDENT_GUIDE.md) · [Rozhraní mozku](AGENT_INTERFACE.md) · [Struktura projektu](PROJECT_STRUCTURE.md)

Naučte auto projet okruh. Nejdřív si vyzkoušejte funkční [lineární mozek](students/agents/AIbrain_linear.py), potom si ze [šablony](Brain_template/AIbrain_TeamName.py) vytvořte vlastní. Oba mozky začínají s náhodnými parametry. První soubor s vahami získáte tréninkem.

**Prezentace** · Ve složce `PPT/` najdete tři PDF. Začněte [Evolučním tréninkem](PPT/01_Evolucni_trenink.pdf) a pokračujte prezentací [Jak navrhnout řízení auta](PPT/02_Metody_rizeni.pdf). Při práci na projektu vám pomůže průvodce [Vlastní agent v AI Cart](PPT/03_Pruvodce_AI_Cart.pdf).

## Spuštění

Kód hry a prezentace si naklonujte z repozitáře [AI_Cart_engine_PUBLIC](https://github.com/karelsafr/AI_Cart_engine_PUBLIC). V terminálu přejděte do složky, kam můžete zapisovat, a spusťte oba příkazy.

```bash
git clone https://github.com/karelsafr/AI_Cart_engine_PUBLIC
cd AI_Cart_engine_PUBLIC
```

Pokud nemáte Git, rozbalte studentský ZIP a otevřete terminál ve složce s `main.py`.

Doporučujeme Python 3.12. Na macOS a Linuxu ověřte verzi příkazem `python3 --version`. Pokud máte více verzí, můžete při vytváření virtuálního prostředí použít přímo `python3.12`.

Pro AI Cart doporučujeme **`pygame-ce`** ([Pygame Community Edition](https://pyga.me/docs/index.html)). Hra využívá například jeho podporu kopírování a vkládání textu. V Pythonu dál pište `import pygame`. Původní balíček `pygame` používá stejný název modulu, proto oba balíčky neinstalujte do jednoho prostředí.

**Máte už v `.venv` původní `pygame`?** Pro vyzkoušení nové instalace použijte ve všech příkazech místo `.venv` nový název, třeba `.venv-ce`. Původní prostředí tak zůstane beze změny.

**První spuštění na macOS nebo Linuxu**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install pygame-ce numpy
.venv/bin/python main.py
```

**První spuštění na Windows v PowerShellu**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install pygame-ce numpy
.\.venv\Scripts\python.exe main.py
```

**Při dalším spuštění** otevřete terminál opět ve složce s `main.py`. Prostředí i balíčky už máte. V tabulce vyberte příkaz podle svého systému.

| Úkol | macOS a Linux | Windows v PowerShellu |
|---|---|---|
| Spustit hru | `.venv/bin/python main.py` | `.\.venv\Scripts\python.exe main.py` |
| Ověřit nainstalovanou verzi | `.venv/bin/python -m pip show pygame-ce` | `.\.venv\Scripts\python.exe -m pip show pygame-ce` |
| Doplnit grafy tréninku | `.venv/bin/python -m pip install matplotlib` | `.\.venv\Scripts\python.exe -m pip install matplotlib` |

Grafy jsou volitelné. Hra i zápis výsledků do CSV fungují bez Matplotlibu. První spuštění ověříte přes **Hraj** na mapě `DefaultRace`. Šipkou nahoru se rozjedete, po nárazu vás **R** vrátí na start a **Esc** do menu.

**Kopírování a vkládání** · Klikněte do textového nebo číselného pole. Stiskem **Ctrl+A** označíte celý obsah, **Ctrl+C** zkopírujete výběr a **Ctrl+V** vložíte text ze schránky. Na Macu použijte **⌘A**, **⌘C** a **⌘V**. [Jak přenést název modelu](STUDENT_GUIDE.md#kopírování-a-vkládání-textu)

## První trénink a kontrola vah

1. V menu ponechte **Agent** `AIbrain_linear` a **Mapa** `DefaultRace`. Otevřete **Trénuj**.
2. Do **Uložit jako** napište `moje_vahy`. Ostatní pole nechte prázdná, stiskněte **START** a počkejte na konec třetí generace. Hra automaticky uloží vítěze poslední generace do `students/saves/moje_vahy.npz`. Pokud už soubor existoval, použijte skutečné jméno nového souboru.
3. Přes **Esc** se vraťte do menu a otevřete **Benchmark**. Vymažte celé pole **Soupiska** včetně `trida`. Do **Ručně** napište `AIbrain_linear:moje_vahy.npz`. Zvolte **KONTROLA** a potom **START**. Auto po krátkém tréninku ještě nemusí dojet.

Zelené auto jede nebo krátce stojí. Po sekundě stání v simulaci je oranžové a může se znovu rozjet. Červená znamená náraz, šedá výjezd z mapy nebo průjezd bránou v protisměru. Po správně projetém kole auto pokračuje přes zelené šipky do dalšího kola. [Tempo tréninku](STUDENT_GUIDE.md#tempo-tréninku) lze měnit za jízdy mezi **0,5×**, **1×**, **2×**, **4×** a **MAX**.

V režimu **Mapa** si vytvořte vlastní trať a uložte ji pod novým jménem. V menu pak do pole **Mapa** napište název bez přípony `.csv`. Postup najdete na konci [studentského návodu](STUDENT_GUIDE.md).

## Vlastní mozek a odevzdání

Zkopírujte `Brain_template/AIbrain_TeamName.py` do `students/agents/MujMozek.py`. V kopii nahraďte všechny výskyty `AIbrain_TeamName` názvem `MujMozek`. Název souboru bez přípony musí přesně odpovídat názvu třídy včetně velikosti písmen. Po restartu hry zvolte v poli **Agent** nový název. [Rozhraní mozku](AGENT_INTERFACE.md) popisuje senzory, řízení, skóre a ukládání vlastních parametrů.

Nejpozději v **16:30** [odevzdejte za tým](STUDENT_GUIDE.md#jak-odevzdat-oba-soubory) do repozitáře [AI_Cart_Submissions](https://github.com/karelsafr/AI_Cart_Submissions) jeden soubor `.py` a jeden odpovídající `.npz`. Například tým Novak odevzdá `MujMozek.py` a `pokus_07.npz`. Název NPZ si volíte sami. Před předáním vyzkoušejte přesně tuto dvojici v Benchmarku pomocí `MujMozek:pokus_07.npz`. Jiný model se stejnými rozměry může kontrolou projít i při záměně.

## Závod třídy

Pro závod vyučující zkopíruje oba soubory každého týmu z GitHubu do [samostatné místní složky](students/submissions/README.md) v `students/submissions/`. V nové instalaci je soupiska **TŘÍDA** prázdná.

```text
students/submissions/
  Novak/
    MujMozek.py
    pokus_07.npz
  Svoboda/
    Auto.py
    vitez.npz
```

- **Benchmark → TŘÍDA → KONTROLA → START** spustí společnou jízdu. Před startem si najděte číslo týmu. Čísla všech aut zůstávají na trati až do výsledků, včetně zastavených aut. **PgUp / PgDn** nebo kolečko mění jen stránku seznamu vpravo. V CSV je startovní číslo `benchmark_order` a umístění `rank`.
- **Souboj** porovná dvě auta. Nejprve vyberte soupisku v Benchmarku, vraťte se přes **Esc** a v Souboji vyberte dva týmy šipkami. Pak zvolte **LOAD MAP → START DUEL**. [Vlastní soupiska a duel](students/README.md#vlastní-soupiska-a-duel) popisuje i ruční výběr.

## Pravidla a výsledky

Na `DefaultRace` jede auto od startu doleva. V režimu **OKRUH** musí projet všech 47 dlaždic ve správném pořadí a směru včetně cílové. Přepnutí na **POLÍČKO** slouží pro jinou úlohu, kde stačí dojet na zvolené místo. Číslování řádků a sloupců začíná nulou. Výchozí start je (8, 4), cíl (8, 5). V duelu se po projetí všech polí měří překročení zelené čáry, proto se časy mohou mírně lišit.

Auta mají stejnou polohu a orientaci na startu a vzájemně se neblokují. Fyzika používá krok 1/45 s. Dojezd přesně na časovém limitu platí. Vlastní paměť a učení v jedné jízdě jsou možné. Každá nová jízda začíná z odevzdaných souborů. Seed inicializuje `random` a běžný generátor `numpy.random`. Student může používat i jiný zdroj náhody. Pokud se jede vícekrát, předem oznamte počet jízd a způsob hodnocení. Každá jízda má vlastní CSV.

| Stav | Význam |
|---|---|
| `FINISHED` | Platný dojezd. Shodné časy sdílejí místo, například 1, 1, 3. |
| `CRASH` / `OUT` | Náraz nebo opuštění mapy. |
| `TIMEOUT` | Vypršel limit jízdy. |
| `DNS` | Vyučující potvrdil vynechání vadné dvojice. |
| `ERROR` | Chyba mozku za jízdy nebo vypršení doby pro odpověď. |
| `STOP` | Ruční zastavení dosud jedoucího auta. |

Ve `students/results/` najdete CSV s časem, průjezdy, názvem týmu, identifikátorem jízdy, pravidly a dostupnými otisky SHA-256 tratě a obou souborů. Pouze dojezdy dostávají pořadí `rank`. Ujetá vzdálenost je pomocný údaj. Při kolizi názvů dostane nový soubor číselnou příponu. Pokud zápis selže, ponechte hru otevřenou, opravte oprávnění nebo název a stiskněte **ULOŽIT ZNOVU**. Ukončením aplikace se neuložené výsledky ztratí.

Sloupec `source` označuje původ dvojice. Hodnota `local` znamená místního agenta s váhami v `students/saves/`, `submissions` dvojici ze složky týmu.

**Jak výsledky zkontrolovat.** Každý přihlášený tým má jeden řádek, včetně vynechaných týmů. U platného dojezdu zkontrolujte `status = FINISHED`, shodu `checkpoints` s `checkpoints_required` a čas `finish_time_s` v limitu. Pořadí je jedna plus počet rychlejších aut. Dvě první místa tedy následuje třetí místo. Ostatní stavy mají prázdný čas dojezdu a pořadí. Vzdálenost `distance_tiles` zahrnuje i zatáčky a případné návraty. Počet kontrolních bodů se počítá samostatně. `py_sha256` a `npz_sha256` slouží k porovnání obsahu souborů se zkontrolovanou dvojicí.

### Co kontrola ověří

Každá dvojice projde importem, konstrukcí, načtením NPZ a třemi zkušebními kroky v samostatném procesu. Pro závod vznikne nový proces každého týmu. Příprava má limit 15 sekund na proces, za jízdy má mozek na odpověď jednu sekundu. Výjimka nebo zacyklení jednotlivého auta neukončí ostatní jízdy. Vlastní `set_parameters` musí ověřit význam a rozměry hodnot. Kontrola nemůže poznat algoritmus, který odevzdané váhy potichu ignoruje.

**Provoz ve třídě.** Studentský Python je spustitelný kód. Závod používá dočasné kopie, omezuje operace se soubory v Pythonu a odděluje týmy. Tato opatření nezaručují izolaci vůči úmyslně škodlivému kódu. Pro neprověřená odevzdání použijte vyhrazené prostředí bez osobních dat a s omezenými oprávněními. Ve volbě **Trénuj** se vybraná vlastní třída importuje přímo do hry.
