# AI Cart · Od vlastního agenta ke společnému závodu

[Studentský návod](../STUDENT_GUIDE.md) · [Rozhraní agenta](../AGENT_INTERFACE.md) · [English](README.en.md)

## Co kam patří

| Složka | Použití |
|---|---|
| `agents/` | Vlastní projekt uložte vedle [AIbrain_linear.py](agents/AIbrain_linear.py). Ponechte zde `__init__.py`. |
| `saves/` | Sem trénink ukládá modely `.npz`. Zpočátku je složka prázdná. |
| `maps/` | Vaše tratě z editoru. Základní mapy `DefaultRace` a `DefaultReset` najdete v `DefaultSettings/`. |
| `submissions/` | [Odevzdání pro závod](submissions/README.md). Každý tým má vlastní podsložku. |
| `results/` | Nové výsledky závodů, záznamy tréninku a případné grafy. |

## První jízda s vlastním souborem NPZ

1. V menu ponechte **Agent** `AIbrain_linear` a **Mapa** `DefaultRace`. Otevřete **Trénuj**.
2. Do **Uložit jako** (`save_as`) zadejte `moje_vahy` a stiskněte **START**. Po dokončení všech generací najdete v nové instalaci vítěze poslední generace ve `students/saves/moje_vahy.npz`.
3. Stiskněte **Esc**, otevřete **Benchmark** a vymažte obsah pole **Soupiska**. Do pole **Ručně** napište `AIbrain_linear:moje_vahy.npz` a zvolte **KONTROLA → START**. Pokud už jste soubor stejného jména měli, použijte skutečný název právě uloženého NPZ.

## Vlastní mozek

Začít můžete kopií [šablony AIbrain_TeamName](../Brain_template/AIbrain_TeamName.py) nebo [lineárního projektu](agents/AIbrain_linear.py). Kopii uložte do `students/agents/` pod novým jménem. Soubor a třída se musí shodovat včetně velikosti písmen, například `MujMozek.py` a `MujMozek`. Přejmenujte i volání konstruktoru na konci souboru. Předpona `AIbrain_` je volitelná. Po přidání nebo změně kódu restartujte hru a v menu zadejte název třídy bez `.py`.

Třídu musí jít vytvořit bez argumentů. Nastavte jí `NAME` a počáteční číselné skóre `score`. Zachovejte metody `decide`, `mutate`, `store`, `get_parameters`, `set_parameters`, `calculate_score`, `passcardata` a `getscore`. Jejich podobu popisuje [AgentProtocol](../core/protocols.py). Typové anotace jsou volitelné. Způsob řízení, hodnocení, mutace a strukturu parametrů si navrhnete sami. Uvnitř `set_parameters` ověřte, že hodnoty a rozměry odpovídají vašemu algoritmu.

## Jak trénovat

V menu zadejte mapu `DefaultRace` a agenta `MujMozek`. Vyberte **Trénuj** a stiskněte **START**. Výchozí běh má 10 aut, 3 generace po 5 sekundách simulace a 3 rodiče. Čas lze zadat jako `2,5` i `2.5`.

Po uložení modelu klikněte do **Uložit jako** (`save_as`). Stiskněte **Ctrl+A** a pak **Ctrl+C**. Tím zkopírujete celý název, například `pokus_07.npz`. V poli **Načíst z** (`load_from`) stiskněte **Ctrl+A** a pak **Ctrl+V**. Na Macu použijte místo Ctrl klávesu **⌘**.

Pro pozorování první zatáčky přepněte na **0,5×**. [Tempo tréninku](../STUDENT_GUIDE.md#tempo-tréninku) můžete změnit bez restartu i v pauze. **MAX** omezuje vykreslování. I při vyšším tempu mozek rozhoduje v každém kroku simulace a dostává vlastní seznam devíti vzdáleností.

V režimu **Trénuj** sledujte barvu auta. Při jízdě i krátkém zastavení je **zelené**. Po celé sekundě stání v čase simulace je **oranžové**, ale mozek dál rozhoduje. Při rozjezdu auto opět zezelená. **Červená** značí náraz, **šedá** vyřazení za průjezd bránou v protisměru nebo výjezd mimo mapu. **Aktivní celkem** zahrnuje zelená i oranžová auta. Pauza se do stání nepočítá.

| Ovládání | Co se stane |
|---|---|
| Postupuje (`cars_to_next`) | Zvolte 1 až `pocet_aut` rodičů. Hra upraví číslo mimo rozsah. Při stejném počtu aut a postupu všech vznikne další generace bez mutací. Zvýšíte-li počet aut přes `RELOAD SET`, může být v předchozí generaci méně rodičů, než požadujete. Zbývající místa zaplní mutovaní potomci. |
| `NEXT GEN` | Ukončí současnou generaci. Po poslední generaci trénink skončí. |
| `RELOAD SET` | Ukončí generaci stejně jako `NEXT GEN`. Pro další generaci převezme `pocet_aut`, `cars_to_next`, `max_time`, `save_as` a `load_from`. Model ze souboru načítá pouze `LOAD`. |
| `SAVE` | Uloží do `students/saves/` auto s nejvyšším skóre v okamžiku stisku. Nejdřív spusťte nebo načtěte trénink. |
| `SAVE BEST` | Uloží nejlepší model ze všech **dokončených** generací tohoto běhu. |
| `LOAD` | Načte model vybrané třídy a zahájí nový běh. Do `load_from` lze zadat název s příponou `.npz` i bez ní. Prázdné pole použije poslední úspěšně uložený model této třídy v tomto spuštění aplikace. |

Necháte-li `save_as` prázdné, aplikace vytvoří jedinečný název. Po doběhu automaticky uloží vítěze poslední generace a zachová starší soubory. Při ručním ukládání potvrdíte přepsání existujícího cíle druhým stiskem stejného tlačítka do pěti sekund.

Po každé dokončené generaci přibude řádek do CSV v `students/results/training_logs/`. S nainstalovaným `matplotlib` se ve výchozím nastavení po každých pěti generacích a na konci běhu aktualizuje graf PNG v `students/results/training_plots/`. CSV funguje samostatně. V editoru **Mapa** ukládejte vlastní tratě do `students/maps/`. V menu pak stačí název mapy.

Na uzavřené trati **Trénuj** dovolí více kol během jedné generace. Zelenými šipkami projeďte zprava doleva. Opačný průjezd zastaví jen dané auto. Pro více kol prodlužte **Čas v s**. Počet kol sledujte na panelu **Nejvíc celých kol**. V editoru značí červená slepý konec a oranžová otevřený výjezd z mapy.

## Co odevzdat

Chcete-li odevzdat rekordmana, po doběhu tréninku `MujMozek` přepište pole `save_as` na `pokus_07` a stiskněte **SAVE BEST**. Ověřte skutečné jméno uloženého souboru.

Na workshopu odevzdejte za tým do repozitáře [AI_Cart_Submissions](https://github.com/karelsafr/AI_Cart_Submissions) **nejpozději v 16:30** jeden soubor `.py` a jeden odpovídající `.npz`. Před odevzdáním je vyzkoušejte společně.

Například k `students/agents/MujMozek.py` s třídou `MujMozek` vyberte vlastní `students/saves/pokus_07.npz`. Po restartu hry zadejte do pole **Agent** název `MujMozek`, zvolte **Trénuj**, do `load_from` napište `pokus_07.npz` a stiskněte **LOAD**. Pro závod vyučující uloží dvojici do místní složky týmu.

```text
students/submissions/Novak/
├── MujMozek.py
└── pokus_07.npz
```

V režimu **TŘÍDA** hra spáruje soubory ze stejné složky týmu. S názvem třídy se musí shodovat pouze jméno souboru Pythonu bez přípony. Model může mít jiný název, pokud jej třída umí načíst. Další modely a podsložky vynechte. Před odevzdáním si dvojici vyzkoušejte i v **Benchmarku** s prázdnou **Soupiskou** a hodnotou `MujMozek:pokus_07.npz` v poli **Ručně**. Podívejte se na [postup odevzdání](../STUDENT_GUIDE.md#jak-odevzdat-oba-soubory).

## Jak uspořádat závod celé třídy

1. Vyučující uloží odevzdání každého týmu do vlastní podsložky `students/submissions/`. V každé má být právě jeden soubor `.py` a jeden `.npz`. Různé týmy mohou použít stejná jména souborů.
2. Otevřete **Benchmark → TŘÍDA**. Pole **Soupiska** se nastaví na `trida`. Při kontrole hra projde pouze složky týmů v `students/submissions/`. Když žádné nejsou, soupiska zůstane prázdná.
3. Zvolte trať a režim. V režimu `OKRUH` na `DefaultRace` musí auta vyjet ze startu (8, 4) doleva a projet postupně 47 dlaždic až do cíle (8, 5). V režimu `POLÍČKO` zvolte řádek a sloupec silnice mimo start. Číslují se od nuly. Výchozí limit je 50 sekund.
4. Stiskněte `KONTROLA` a porovnejte seznam s odevzdanými týmy. Po úspěšné kontrole stiskněte `START`. Kliknutím na chybný řádek zobrazíte podrobnosti. Po opravě nebo změně nastavení kontrolu zopakujte. Pokud projde jen část týmů, můžete přes `VYNECHAT + START` spustit závod platných týmů. Vynechané týmy dostanou v CSV stav `DNS`.
5. Startovní čísla vidíte u všech aut včetně zastavených až do zobrazení výsledků. Kolečkem nebo `PgUp` a `PgDn` během závodu listujete jen přehledem týmů a jejich postupu vpravo. Při společném startu má skupina aut tabulku se všemi jejich čísly.
6. Výsledkové CSV najdete ve `students/results/`. Startovní číslo `benchmark_order` propojuje auto s týmem. Pořadí `rank` vychází z času v cíli. Shodné časy znamenají shodné místo. U nedojetých aut sledujte důvod ukončení ve sloupci `status`. Hodnota `distance_tiles` udává ujetou vzdálenost.

```text
students/submissions/
├── Novak/
│   ├── MujMozek.py
│   └── pokus_07.npz
└── Svoboda/
    ├── Auto.py
    └── vitez.npz
```

V CSV poznáte původ dvojice podle `source`. Hodnota `submissions` označuje týmovou složku a `local` místní třídu s modelem ze `saves/`.

### Vlastní soupiska a duel

Pro výběr konkrétních dvojic z uvedených složek uložte následující text v UTF-8 jako `students/finale.yaml`. V benchmarku zadejte do pole **Soupiska** hodnotu `finale.yaml` a stiskněte **KONTROLA**. Pište každý údaj na samostatný řádek.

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

- Povinná jsou pole `agent` a `save`. Do `agent` napište jméno třídy bez `.py`, do `save` přesné jméno modelu **včetně** `.npz`. Tím vyberete jeden model i ze složky s více verzemi.
- Volitelné `folder` je název složky pod `students/submissions/`, kde leží oba soubory. Bez `folder` se třída hledá ve `students/agents/` nebo `Brain_template/` a model vždy ve `students/saves/`.
- Volitelné `team` určuje jméno týmu na obrazovce a v CSV. Výchozí je jméno složky, případně třídy. Každý tým i každou dvojici souborů uveďte jen jednou. Při kontrole duplicit se nerozlišují velká a malá písmena. Stejné názvy souborů v různých týmových složkách jsou v pořádku.

Pro dvě auta vyberte v benchmarku soupisku, vraťte se přes **Esc** do menu a otevřete **Souboj**. Tlačítky `<` a `>` zvolte týmy nebo vyplňte dvojice třída a soubor ručně. Při shodných názvech u více týmů použijte šipky. Tlačítkem `START DUEL` spustíte celé kolo. Po návratu zprava musí auto projet zelenou bránou. Průjezd červenou bránou opačným směrem jízdu ukončí. Při dojezdu ve stejném kroku auta sdílejí první místo. Pokud nedojede ani jedno, souboj nemá vítěze.
