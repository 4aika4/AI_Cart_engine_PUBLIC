# AI Cart V2 · Mapa projektu

[English version](PROJECT_STRUCTURE.en.md) · [Studentský návod](STUDENT_GUIDE.md) · [Rozhraní agenta](AGENT_INTERFACE.md)

Student trénuje jednu třídu agenta a odevzdá její zdrojový soubor a zvolené parametry. Vyučující může v režimu **Benchmark** pustit celou třídu na jednu trať. Pro pochopení kódu je důležité rozlišit dvě místa, kde se načítají mozky. Trénink vybírá třídu z registru. Při závodě určuje každého účastníka konkrétní dvojice souborů ze soupisky.

## Kam patří data

| Umístění | Kdo s ním pracuje a k čemu slouží |
|---|---|
| `students/agents/` | Student sem uloží soubor Pythonu. Název souboru bez `.py` musí souhlasit se jménem třídy. |
| `students/saves/` | Trénink sem zapisuje a odtud načítá parametry v souborech `.npz`. |
| `students/maps/` | Editor sem ukládá vlastní tratě ve formátu CSV. |
| `students/submissions/<tým>/` | Vyučující zde ponechá jednu dvojici `.py` a `.npz` daného týmu pod původními názvy. |
| `students/*.yaml` | Vlastní startovní listiny vyučujícího, například `students/finale.yaml`. |
| `students/results/` | Benchmark zapisuje výsledky do CSV. Trénink ukládá přehledy generací do `training_logs/` a volitelné grafy do `training_plots/`. |
| `Brain_template/` | Obsahuje pouze [šablonu AIbrain_TeamName](Brain_template/AIbrain_TeamName.py), která ukazuje rozhraní mozku. |
| `DefaultSettings/` | Výchozí okruh `DefaultRace.csv` a prázdná mapa se startem `DefaultReset.csv`. |
| `PPT/` | Tři prezentace v PDF o evolučním tréninku, řízení auta a tvorbě vlastního agenta. |

V nové instalaci si můžete vybrat ze dvou tříd. Výchozí [AIbrain_linear](students/agents/AIbrain_linear.py) řídí auto podle senzorů. Pro vlastní řešení zkopírujte šablonu `AIbrain_TeamName` do `students/agents/MujMozek.py`, přejmenujte třídu i volání konstruktoru na `MujMozek` a doplňte algoritmus. Po změně kódu hru restartujte.

Složky `students/saves/`, `students/maps/` a `students/results/` jsou připravené pro nový běh. První NPZ vytvoříte tréninkem na `DefaultRace`. V `students/submissions/` je zatím jen [návod k odevzdání](students/submissions/README.md). Další postup najdete v [přehledu pro studenty](students/README.md).

Ke změně studentského algoritmu stačí upravit daného agenta. Změny fyziky, kontrolních bodů nebo soutěžních pravidel se naopak týkají celé třídy. Předepsané metody shrnuje [AgentProtocol](core/protocols.py).

## Od spuštění po první jízdu

1. [main.py](main.py) načte modul `pygame` z doporučeného balíčku `pygame-ce`, načte obrázky z `assets/racing-pack/` přes `core/TextureAtlas.py` a připraví mapu pro editor. Rozměry, názvy dlaždic, rychlosti a úhly paprsků určuje [constants.py](constants.py).
2. [AgentRegistry](core/AgentRegistry.py) při startu pouze sestaví seznam souborů. V `students/agents/` hledá dříve než v `Brain_template/`. Pokud je k dispozici `AIbrain_linear`, nabídne jej jako výchozí. Až volba **Trénuj** importuje vybranou třídu do procesu hry a zkontroluje její metody. Případnou chybu ukáže menu a ponechá zadaný název k opravě.
3. [SceneManager](scenes/SceneManager.py) předává aktivní scéně události, aktualizaci a vykreslení. [MenuScene](scenes/MenuScene.py) používá pole **Mapa** pro ruční jízdu a trénink. Prázdné pole znamená `DefaultRace`. Pole **Agent** využívá pouze trénink. Tlačítka, textová pole a mřížka jsou v `UI/`.
4. V tréninku, souboji a benchmarku [AI_car](my_sprites/AI_car.py) předává polohu a rychlost metodě `passcardata`, volá `decide` s devíti vzdálenostmi a čte plyn, brzdu, zatáčení vlevo a vpravo. Hodnota nad 0,5 aktivuje příslušnou akci. Po pohybu aktualizuje paprsky a volá `calculate_score`.

### Menu a ovládání

Klikněte na položku nebo ji vyberte šipkami ↑ a ↓ a potvrďte Enterem. Esc se ze scény vrací do menu. V hlavním menu Esc ukončí hru.

| Položka | Co se otevře |
|---|---|
| **Hraj** | [Ruční jízda](scenes/PlayGameScene.py) na mapě z menu. Auto na startu míří doleva. |
| **Mapa** | [Editor](scenes/MapEditorScene.py) s vlastní rozpracovanou mapou. Při prvním otevření začíná na `DefaultReset`. |
| **Trénuj** | [Trénink](scenes/TrainingScene.py) agenta a mapy z menu. Novou populaci spustí **START**, pokračování z modelu **LOAD**. |
| **Souboj** | [Dvě auta](scenes/DuelScene.py) s výběrem z aktuální soupisky benchmarku nebo s ručním zadáním. |
| **Benchmark** | [Závod](scenes/BenchmarkScene.py) s vlastní soupiskou, tratí a pravidly cíle. |
| **Konec** | Ukončení hry. |

V režimu **Hraj** řídíte [auto](my_sprites/car.py) šipkami. ↑ přidává plyn, ↓ brzdí až do zastavení. Při jízdě zatáčíte pomocí ← a →. Po uvolnění plynu auto zpomaluje. Při nárazu do zdi nebo výjezdu mimo mapu zastaví. Klávesou **R** vrátíte auto na start během jízdy i po nárazu. **Esc** nebo **Backspace** vás vrátí do menu. Ruční jízda neměří čas ani pořadí.

Po kliknutí do [textového pole](UI/TextInput.py) se kurzor přesune na konec. Celý obsah označíte pomocí Ctrl+A (na Macu ⌘A) a výběr zkopírujete pomocí Ctrl+C (⌘C). Ctrl+V, ⌘V nebo Shift+Insert vloží jeden řádek a nahradí označený text.

## Trať a editor

`SceneManager.prepare_track()` vytvoří [Track](core/tracks.py) se jménem, cestou, otiskem SHA-256 zdrojového CSV, vykreslenou mapou, překážkami a startovní pozicí. Vše nejprve vzniká mimo aktivní scénu. Po úspěšné kontrole převezme správce mapu voláním `use_track()`. Neúspěšný výběr mapy v menu ponechá uživatele u vstupních polí.

- [CsvTileMap](core/CsvTilemap.py) očekává UTF-8, čárky a mřížku 10 × 10. Tečku a prázdnou buňku převádí na trávu. Povolí pouze názvy ze slovníku `tilesides`. Start `road_dirt42` musí být právě jednou na pozici `(8, 4)` při číslování od nuly, tedy v devátém řádku a pátém sloupci CSV.
- [Blocks](my_sprites/block.py) vytváří ze stejné mřížky kolizní hrany a masku pro měření vzdáleností. V průběhu jízdy scéna používá trať připravenou pro daný běh.
- [TrainingSensors](core/training_sensors.py) čte při tréninku masku z `Blocks`. Hra může spojit osm jednotkových posunů paprsku, jen když má předem ověřené volné okolí. U stěn a okrajů mapy kontroluje každý pixel. Editor po změně dlaždice volá `Blocks.constructBG()`. Tím obnoví masku a zneplatní stará měření i připravené pozadí. Stejnou cestu použijte při rozšíření editoru.
- **Mapa** uchovává rozpracovanou trať při návratu do menu. Opakované klikání levým tlačítkem na stejnou buňku střídá typy v pořadí `tilecicle` z [constants.py](constants.py) pomocí [VectorIterator](core/VectorIterator.py). Poslední možností je tráva. Start je pevný.
- **Load** načte pojmenovanou mapu, **RESET** vrátí prázdnou mapu se startem. Obě akce při úspěchu nahradí rozpracovanou mapu, proto změny nejdřív uložte pomocí **Save map**. Zadejte jméno bez cesty, s příponou `.csv` i bez ní. Přepsání existující vlastní mapy potvrďte tlačítkem **Přepsat?**. Výchozí mapy uložte pod novým jménem.
- Chcete-li vyzkoušet uloženou trať, stiskněte Esc, do pole **Mapa** v menu zadejte její jméno a vyberte **Hraj** nebo **Trénuj**. V souboji a benchmarku zadejte jméno přímo do pole **Trať**.
- [course.py](core/course.py) kontroluje uzavřený okruh pro souboj a režim **OKRUH** v benchmarku. Hodnoty `tilesides` označují uzavřené strany dlaždic. Hra sleduje otevřené strany od startu doleva až k návratu zprava přes poslední dlaždici `(8, 5)`. **Hraj**, **Trénuj** a editor dokážou otevřít i nehotovou trať.

Editor obnovuje po každé změně stejnou geometrii jako hra. Dvě sousední uzavřené strany tvoří jednu stěnu. Její rozsah zachovává původní kolizní plochu uvnitř mapy. Při nesouladu stran označuje červený pruh slepý konec. Oranžový pruh ukazuje otevřený výjezd mimo mapu. Senzory tam měří vzdálenost k okraji a výjezd se vyhodnotí jako `OUT`. Kolize se řídí hranami dlaždic a obdélníkem auta. Zaoblení obrázku zatáčky je grafické.

## Trénink a přenos parametrů

[TrainingScene](scenes/TrainingScene.py) obsluhuje tlačítka a zobrazuje statistiky. [TrainingClock](core/training_clock.py) plánuje [tempo tréninku](STUDENT_GUIDE.md#tempo-tréninku). Po přetížení nebo pauze hra nedohání zmeškaný čas. Při **2×** a **4×** může mezi snímky provést několik samostatných kroků. **MAX** navíc omezuje překreslování.

[TrainingCar](core/training_lap.py) měří stání v čase simulace. Barevné obrázky sdílejí všechna auta stejné velikosti. U otočených obrázků se zachovává přesný úhel, protože rozměry určují kolizní obdélník. Každé auto má vlastní polohu i obdélník. Trénink použije pro všechna auta v jednom kroku stejný seznam obdélníků mantinelů. Řazení při kreslení nemění pořadí aut při hodnocení.

Zelené auto jede nebo krátce stojí. Po sekundě stání v simulaci je oranžové, dál rozhoduje a při rozjezdu opět zezelená. Pauza se do stání nepočítá. Červená označuje náraz a šedá průjezd v protisměru nebo výjezd mimo mapu. Počítadlo **Aktivní celkem** zahrnuje zelená i oranžová auta.

[Car_manager](core/car_manager.py) používá krok 1/45 s a poslední krok zkrátí podle časového limitu. V každém kroku vyhodnotí všechna aktivní auta. Na konci generace vybírá rodiče podle studentského `score`. Pro další generaci vytvoří pro každé auto novou instanci, obnoví parametry vybraného rodiče a mutuje potomky mimo zachovanou skupinu. Při stejném počtu aut a postupu všech rodičů žádné mutace nevzniknou. Pokud přes **RELOAD SET** zvětšíte populaci nad počet dostupných rodičů, volná místa obsadí mutovaní potomci.

Při shodné poloze, směru, úhlech paprsků a stejné masce může hra použít již spočtené vzdálenosti. Každý mozek dostane vlastní seznam. Rychlost a polohu dostane před každým rozhodnutím i při zrychleném tréninku.

[parameters.py](core/parameters.py) používá stejnou cestu pro dědění i obnovení parametrů ze souboru. `get_parameters()` poskytuje slovník zapisovatelný do NPZ. `set_parameters()` dostává otevřený soubor NPZ nebo při volbě `PARAMETER_FORMAT = "dict"` slovník. Načítání používá `allow_pickle=False`. Za význam klíčů a kontrolu rozměrů odpovídá konkrétní agent. Přechodné údaje jedné jízdy se mezi generacemi přenesou pouze tehdy, když je agent sám uloží do parametrů.

Automatické uložení po doběhu patří vítězi poslední generace. **SAVE** ukládá současného vítěze. **SAVE BEST** ukládá rekordmana ze všech dokončených generací aktuálního běhu. [TrainingLogger](core/TrainingLogger.py) zapisuje řádek za každou dokončenou generaci. V CSV odpovídá `load_from` skutečnému zdroji vah na začátku běhu i po **RELOAD SET**. Grafy vyžadují volitelný Matplotlib, interval určuje `TRAINING_PLOT_EVERY`.

[Jednosměrnou bránu](core/training_lap.py) vyhodnocuje pouze trénink na uzavřené trati. Střed auta překračuje čáru na startovní dlaždici. Průjezd zprava po celé trase přidá kolo. Pohyb opačně znamená `WRONG_WAY`. Šipky v [tréninkové scéně](scenes/TrainingScene.py) nevstupují do masky senzorů. Čas a ujetá vzdálenost rostou přes všechna kola dané generace.

## Společný závod

### Jak se sestavuje soupiska

[BenchmarkScene](scenes/BenchmarkScene.py) odděluje kontrolu účastníků od startu. [roster.py](core/roster.py) vybere zdroj podle pole **Soupiska**.

- **TŘÍDA** nastaví `trida`. Hra prochází `students/submissions/`. V každé složce týmu hledá přímo jeden rozbalený soubor `.py` a jeden `.npz`. Dva týmy mohou použít shodné názvy souborů. Volně položený `.py` nebo `.npz` mimo složku týmu ohlásí jako chybu.
- Pro vlastní seznam zadejte název souboru ze složky `students/`. Pro ruční párování vymažte pole **Soupiska** a dvojice uveďte v poli **Ručně**. Pro první místní jízdu nastavte při tréninku `AIbrain_linear` pole `save_as` na `moje_vahy` a nechte běh dokončit. V benchmarku pak do pole **Ručně** napište `AIbrain_linear:moje_vahy.npz`. Pokud hra kvůli shodě názvů vytvořila jiný soubor, použijte jeho skutečný název.

Pokud obsahuje složka více modelů, lze potřebnou dvojici určit v samostatném seznamu, například `students/finale.yaml`. Do pole **Soupiska** pak napište `finale.yaml`.

```yaml
agents:
  - team: Novak
    folder: Novak
    agent: MujMozek
    save: pokus_07.npz
  - team: Svoboda
    folder: Svoboda
    agent: Auto
    save: vitez.npz
```

První položka vybírá `students/submissions/Novak/MujMozek.py` a `students/submissions/Novak/pokus_07.npz`. Bez `team` se použije název složky, případně název třídy. Bez `folder` hra hledá třídu v `students/agents/` nebo `Brain_template/` a parametry ve `students/saves/`. Při shodě názvu studentské třídy a šablony vyžaduje soutěž samostatnou složku týmu. Čtečka podporuje jednoduchý seznam položek YAML a textový seznam dvojic.

### Co se děje při kontrole a za jízdy

- **KONTROLA** zobrazí všechny dvojice a případné chyby. Po kontrole spustí jízdu **START**. Pokud část dvojic neprošla, tlačítkem **VYNECHAT + START** vyučující výslovně potvrdí jejich vynechání. Ve výsledcích zůstanou se stavem `DNS`. Název souboru NPZ je volný. Kontrola ověří načtení parametrů. Původ modelu porovnejte s odevzdáním, protože stejné klíče a rozměry může používat více mozků.
- [race.py](core/race.py) spouští pro každého účastníka [race_worker.py](core/race_worker.py) v samostatném procesu. Při kontrole se v něm ověří import, konstruktor, rozhraní, parametry a tři zkušební kroky. Pro start vznikne nový proces se stejnou ověřenou dvojicí. Změna otisku některého souboru vyžaduje novou kontrolu.
- Hra řídí fyziku, měří čas a kontroluje průjezd. Proces týmu dostává údaje o autě a vrací čtyři řídicí hodnoty. Překročení doby odpovědi nebo chyba jednoho mozku ukončí jízdu daného auta. Oddělené procesy a omezení operací v Pythonu pomáhají zachytit chyby. Pro nedůvěryhodný kód je nutná také izolace na úrovni operačního systému.
- V režimu **OKRUH** musí auto projet předepsanými dlaždicemi ve správném pořadí a směru. Čas se zastaví při vjezdu středu auta na poslední dlaždici `(8, 5)`. V režimu **POLÍČKO** stačí dosáhnout zvolené dlaždice silnice mimo start. Výchozí cíl je `(8, 5)` a limit 50 sekund. Simulace používá krok 1/45 s a poslední krok zkrátí podle limitu. Dojezd přesně na hranici se započítá.
- [BenchmarkScene](scenes/BenchmarkScene.py) ukazuje startovní čísla všech aut, která odstartovala. Zůstávají vidět i po zastavení auta až do zobrazení výsledků. Kolečkem nebo **PgUp / PgDn** během závodu listujete jen seznamem týmů a jejich postupu vpravo. [Rozmístění čísel](scenes/benchmark_labels.py) zohledňuje okraj mapy, pozice ostatních aut i štítků. Při společném startu sdílejí auta tabulku se všemi čísly.
- [results.py](core/results.py) připravuje společné pořadí pro obrazovku a CSV. Místo získají pouze dojetá auta podle času. Stejný čas znamená sdílené místo. `benchmark_order` označuje startovní číslo a `rank` umístění. Výsledky zaznamenají také nestartující týmy, chyby, pravidla jízdy a dostupné otisky souborů. Poslední sloupec `source` určuje původ dvojice. Hodnota `submissions` označuje složku týmu v `students/submissions/` a `local` místní dvojici bez `folder`.

### Souboj dvou aut

1. V **Benchmarku** vyberte soupisku, například **TŘÍDA** se dvěma odevzdáními. Stiskněte Esc a otevřete **Souboj**. [DuelScene](scenes/DuelScene.py) načte aktuální seznam a předvybere první dvě dostupné dvojice. Závod celé třídy kvůli tomu nemusíte spouštět.
2. Tlačítky `<` a `>` vedle čísla auta změňte tým nebo vyplňte jméno třídy a souboru `.npz` ručně. Pokud mají týmy stejná jména souborů, vyberte je tlačítky. I při prázdné soupisce můžete zadat místní dvojice.
3. Vyplňte **Trať** a **Limit v sekundách**. Výchozí je `DefaultRace` a 50 s. **LOAD MAP** zkontroluje okruh. **START DUEL** znovu načte mapu, ověří obě dvojice a spustí auta ze stejného místa.

Po průjezdu všemi kontrolními body se čas zastaví při překročení zelené čáry zprava doleva. Přejezd červené čáry zleva doprava ukončí jízdu pro opačný směr. Při stejném čase se auta dělí o první místo. Pokud žádné nedojede, souboj nemá vítěze. Výsledky souboje se zobrazí pouze na obrazovce. Chcete-li porovnat oba týmy i v CSV, spusťte s nimi samostatný závod v režimu **Benchmark**.
