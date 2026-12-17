# Jak připojit vlastní mozek do AI Cart

[English version](AGENT_INTERFACE.en.md) · [Studentský návod](STUDENT_GUIDE.md)

**Odevzdáváte dva soubory.** V souboru `.py` je váš algoritmus. V souboru `.npz` jsou parametry, se kterými má auto závodit. Můžete vytvořit vlastní pravidla řízení, neuronovou síť i kombinaci obou přístupů. Způsob mutace, tréninkové skóre a jména parametrů určujete sami.

## Jména a umístění

V režimu **TŘÍDA** (`trida`) hra páruje soubory v `students/submissions/<tým>/` podle složky týmu a přípon. Jméno týmu, název třídy a název modelu si můžete zvolit nezávisle. Postup ukazuje [příklad odevzdání](STUDENT_GUIDE.md#jak-odevzdat-oba-soubory).

| Součást | Příklad pro lokální trénink | Pravidlo |
|---|---|---|
| Zdrojový kód | `students/agents/MujMozek.py` | Soubor a třída se jmenují stejně včetně velikosti písmen. |
| Třída | `class MujMozek` | Do menu napište `MujMozek` bez přípony. Konstruktor přijímá volání `MujMozek()`. |
| Parametry | `students/saves/pokus_07.npz` | Název souboru si zvolíte. Musí patřit ke správné třídě. |

Předpona `AIbrain_` je volitelná. Pro název třídy použijte platný identifikátor Pythonu. Registr vynechává soubor `__init__.py`. Trénink upřednostňuje `students/agents/` před `Brain_template/`. Pokud je stejný název v obou složkách, benchmark místní dvojici odmítne. Pro vlastní kopii šablony proto zvolte jiné jméno souboru i třídy. Po změně zdrojového kódu hru znovu spusťte.

[Šablona AIbrain_TeamName](Brain_template/AIbrain_TeamName.py) ukazuje požadované metody. [AIbrain_linear](students/agents/AIbrain_linear.py) je první projekt přímo v `students/agents/`. Každý mozek si při načtení kontroluje svoje parametry. Názvy i tvary vlastních parametrů si volíte sami.

| Dodaný mozek | Co očekává ve svém NPZ |
|---|---|
| `AIbrain_TeamName` | `w1` a `w2`, každé pole obsahuje čtyři konečná čísla. `NAME` je volitelné. |
| `AIbrain_linear` | Matice `W` se čtyřmi řádky a alespoň jedním sloupcem, čtyři posuny `b` a popisek `NAME`. Výchozí matice má devět sloupců pro devět senzorů. |

Oba dodané mozky začínají s náhodnými parametry. První NPZ vznikne při uložení výsledku tréninku. Pro vlastní mozek si vytvořte jeho vlastní sadu vah.

Instance má čitelný popisek `NAME` a konečné číselné skóre `score`. Dědění ze společné základní třídy ani typové anotace nejsou nutné. Lze použít i `__slots__`. Typová nápověda pro osm metod je v [AgentProtocol](core/protocols.py).

## Jak probíhá jeden krok

Hra volá následující metody v každém kroku každého aktivního auta, i když stojí. Krok trvá 1/45 sekundy simulace. Poslední může být kratší, aby jízda skončila přesně v časovém limitu. [Tempo tréninku](STUDENT_GUIDE.md#tempo-tréninku) nemění rozhraní mozku ani formát NPZ.

1. **`passcardata(x, y, speed)`** před pohybem přijme polohu středu auta v pixelech a rychlost v pixelech za sekundu simulace. Počátek je vlevo nahoře. Tyto údaje můžete využít nebo ignorovat.
2. **`decide(data)`** dostane devět vzdáleností k překážkám v dlaždicích. Úhly vůči směru jízdy jsou `[-90, -45, -20, -5, 0, 5, 20, 45, 90]` stupňů. `data[0]` míří doprava, `data[4]` přímo před auto a `data[8]` doleva. Při prvním rozhodnutí dostanete devět nul. Skutečné vzdálenosti hra poprvé změří na konci prvního kroku, i když auto stojí. Každé další rozhodnutí vychází z měření na konci předchozího kroku. Při rozjezdu se mohou opakovat, protože paprsky měří po pixelech. Vraťte posloupnost, jejíž první čtyři prvky jsou konečná reálná čísla v pořadí **plyn, brzda, doleva, doprava**. Hra aktivuje každý povel s hodnotou vyšší než `0.5`. Například `[1.2, 0, -1, 0.8]` znamená přidat plyn a zatáčet doprava. Další prvky hra ignoruje.
3. Po pohybu a změření paprsků volá hra **`calculate_score(distance, time, no)`**. Celková ujetá vzdálenost je v dlaždicích a čas od startu v sekundách simulace. Pomocný argument `no` můžete ignorovat. Nastavte `self.score`. Vyšší hodnota je při výběru rodičů lepší.

**Zrychlení** můžete od druhého kroku odhadnout jako `(speed - previous_speed) * 45` v px/s². Uložte si proto předchozí rychlost. Čas mezi vykreslenými snímky se mění s tempem tréninku a pro výpočet se nehodí.

Povinná metoda **`getscore()`** vrací aktuální `self.score`. Při výběru rodičů hra čte přímo atribut `score`. V soutěži rozhodují společná pravidla trati a čas měřený hrou. Hra neporovnává tréninková skóre různých týmů.

## Co se přenáší mezi generacemi

| Metoda | Co má udělat |
|---|---|
| `mutate()` | Změnit parametry potomka a připravit aktuální hodnoty pro uložení. |
| `store()` | Připravit parametry v paměti. Metodu zavolejte ve vlastním kódu podle potřeby. Hra získává hodnoty k uložení přes `get_parameters()`. |
| `get_parameters()` | Vrátit aktuální slovník parametrů včetně všech údajů, které se mají dědit. |
| `set_parameters(parameters)` | Zkontrolovat a obnovit parametry na nové instanci. Při nesouladu vyvolat výjimku se srozumitelným důvodem. |

**Každé auto nové generace má novou instanci.** Hra převede slovník rodiče na NPZ v paměti a předá jej každému novému mozku zvlášť. Pro potomky navíc zavolá `mutate()`. Zahrňte proto do slovníku i případné dědičné nastavení mutace. Počet průjezdů startem, poslední zatočení nebo historii rychlosti obvykle vynulujete v konstruktoru.

Základní trénink má 10 aut, 3 generace včetně první populace, 3 rodiče a čas 5 sekund simulace na generaci. Přechod do další generace tedy vytvoří 3 kopie rodičů a 7 mutovaných potomků. Při LOAD dostane první auto načtené parametry a zbývající auta jejich mutace.

## Co obsahuje NPZ

Použijte vlastní řetězcové klíče a hodnoty podporované funkcí `numpy.savez`, například čísla, řetězce nebo číselná pole. Vyhněte se klíčům `file` a `allow_pickle`, které mají v této funkci zvláštní význam. Každou hodnotu musí jít načíst pomocí `allow_pickle=False`. Slovníky vnořené do hodnot a pole typu `object` nejsou vhodné. Uložení popisku `NAME` do NPZ závisí na vašem `set_parameters`. Mozek `AIbrain_linear` ho vyžaduje, pro `AIbrain_TeamName` je volitelný.

- Výchozí režim `PARAMETER_FORMAT = "npz"` předá metodě `set_parameters` skutečný `numpy.lib.npyio.NpzFile`. Po návratu z metody se archiv zavře. Zkopírujte si z něj potřebné hodnoty.
- Pokud vyžadujete slovník, nastavte ve třídě `PARAMETER_FORMAT = "dict"`. Hodnoty ze souboru mohou být i nulorozměrná pole NumPy. Číselný skalár lze získat pomocí `.item()`.
- Formát je stejný při LOAD, přechodu mezi generacemi i soutěži. Při neplatných datech vyvolejte například `ValueError`. Návrat `None` znamená úspěch a výslovné `False` odmítnutí parametrů. Chybnou dvojici neřešte dosazením náhodných vah.

**Kontrola skutečně načtených vah.** Aplikace odmítne duplicitní klíče, dvojice jako `k` a `k.npy` a při ukládání také vyhrazená jména `file` a `allow_pickle`. Při chybě můžete vyvolat výjimku nebo vrátit `False` včetně `np.bool_(False)`. V tréninku se stejný obsah NPZ ověří na zkušebním autě a samostatně načte do každé nové instance. V závodě se po kontrole porovnají otisky souboru Pythonu a NPZ. Při změně dvojice zopakujte **KONTROLU**.

Vyzkoušejte obnovu do nového objektu. Před i po ní zadejte stejné polohy, rychlosti a senzory ve stejném pořadí a porovnejte výstupy `decide`. U náhodného řízení nastavte pro pokus stejný počáteční stav generátoru. Potom na kopii změňte některou významnou váhu a zvolte vstup, na který by změna měla působit. Hra sama nepozná, že dvě sítě s podobnými klíči používají různé aktivační funkce, ani zda rozhodování závisí na všech hodnotách.

**Průjezdy v tréninku.** Kolo se počítá samostatně pro každé auto. Průjezd ve správném směru zachová hodnoty `distance` a `time`, historii i naučené parametry. Skóre zůstává na vašem algoritmu. [Příklad s více koly](STUDENT_GUIDE.md#trénink-přes-více-kol)

## Jak si ověřit formát u lineárního mozku

Pro `AIbrain_linear` vyberte **Trénuj**, do **Uložit jako** napište `moje_vahy` a stiskněte **START**. Po doběhu najdete v `students/saves/moje_vahy.npz` matici `W` tvaru `(4, 9)`, vektor `b` tvaru `(4,)` a popisek `NAME`. V metodě `decide` se každý řádek matice použije pro jeden povel. Výstup pro devět senzorů `x` je `W @ x + b`.

V **Benchmarku** vymažte **Soupisku**, do **Ručně** zadejte `AIbrain_linear:moje_vahy.npz` a stiskněte **KONTROLA → START**. Pro vlastní třídu a její uložené parametry použijte například `MujMozek:pokus_07.npz`. Vždy dosaďte skutečný název uloženého souboru.

## Před odevzdáním

1. Vyberte, kterou sadu parametrů chcete poslat. **SAVE** uloží nejlepší auto aktuální generace. **SAVE BEST** uloží rekord z dokončených generací. Automatické uložení vybere vítěze poslední generace. Výsledek najdete v `students/saves/`.
2. Spusťte hru znovu. Vyberte svou třídu, do `load_from` napište přesné jméno vybraného modelu a stiskněte **LOAD**. Ověřte jízdu i přechod do další generace. Při chybě zkontrolujte kód a parametry ve dvojici.
3. Odevzdejte vlastní `.py` a ověřené `.npz`. Vyučující určí identitu týmu podle složky `students/submissions/<tým>/` nebo soupisky. Údaj `NAME` slouží pouze jako popisek.

## Co má k dispozici soutěžní auto

Před závodem hra zkontroluje import, vytvoření objektu, načtení modelu a tři zkušební kroky. Pro vlastní jízdu spustí nový proces z původních souborů. Během jedné jízdy si můžete uchovávat stav. Při další jízdě se začíná znovu od odevzdaných parametrů.

V procesu jsou k dispozici vaše dva soubory, `constants.py`, `core.parameters` a instalované knihovny. Počítejte s omezeným přístupem k souborům a se zákazem zápisu. Všechen vlastní kód zahrňte do jednoho modulu. Nepoužívejte importy z herních scén, síť ani interaktivní vstup. Dodatečné knihovny si předem ověřte s vyučujícím. Chyba či překročení času odpovědi může ukončit jízdu vašeho auta.
