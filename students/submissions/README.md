# Startovní listina · Class roster

[English](#english) · [Návod pro studenty](../../STUDENT_GUIDE.md)

Sem patří pouze týmy aktuální třídy. Při instalaci je tu jen tento návod. Bez odevzdání hlásí **TŘÍDA** prázdnou soupisku.

## Jak připravit složky

Pro každý tým vytvořte jednu složku. Do ní vložte přímo **jeden soubor `.py` a jeden soubor `.npz`**. Pokud tým pošle `Novak.zip`, rozbalte ho tak, aby složka `Novak` vznikla jen jednou. Hra nečte samotné ZIPy ani vnořené složky.

```text
students/submissions/
├── Novak/
│   ├── MujMozek.py
│   └── pokus_07.npz
└── Svoboda/
    ├── Auto.py
    └── vitez.npz
```

Soubor `MujMozek.py` musí obsahovat třídu `MujMozek`, která umí načíst svůj model `pokus_07.npz`. Ve druhém týmu načítá třída `Auto` z `Auto.py` soubor `vitez.npz`. NPZ se může jmenovat libovolně. Různé týmy mohou použít stejná jména souborů. Složky týmů musí mít jedinečné názvy i bez rozlišení velikosti písmen. Při více modelech určete jeden ve [vlastní soupisce YAML](../README.md#vlastní-soupiska-a-duel) nebo ponechte ve složce pouze vybranou dvojici.

## Před startem a během závodu

1. Přesuňte cvičná odevzdání a práce jiných tříd mimo `students/submissions/`. Zkontrolujte původ kódu. Procesy týmů běží odděleně, pro nedůvěryhodný kód použijte i izolaci na úrovni operačního systému.
2. Zvolte **Benchmark → TŘÍDA → KONTROLA**. Porovnejte seznam týmů, názvy tříd a modely s odevzdáním. Různé mozky někdy umějí načíst stejně pojmenované matice. Původ NPZ proto ověřte i u dvojic, které prošly kontrolou. Kliknutím na řádek zobrazíte podrobnosti. Po opravě či výměně souboru kontrolu zopakujte.
3. Po úspěšné kontrole stiskněte **START**. Pokud prošla jen část týmů, můžete přes **VYNECHAT + START** spustit závod platných týmů. Vynechané týmy budou v CSV se stavem `DNS`.
4. Startovní čísla všech aut, která odstartovala, zůstanou viditelná až do zobrazení výsledků, i když auto zastaví. Kolečko a **PgUp / PgDn** listují během jízdy pouze přehledem týmů vpravo. Hra měří čas v sekundách simulace bez ohledu na tempo zvolené v tréninku.
5. V CSV ve `students/results/` najdete číslo auta v `benchmark_order`, umístění v `rank` a otisky souborů v `py_sha256` a `npz_sha256`. Dvojice ze složek týmů mají v `source` hodnotu `submissions`.

[Pravidla závodu a ochrana dat](../../README.md) · [Výběr pomocí YAML](../README.md#vlastní-soupiska-a-duel)

## English

Keep only current teams here. A fresh copy contains just these instructions. Without submissions, **TŘÍDA** (Class) reports an empty roster.

### Preparing the folders

Use one folder per team and place **one `.py` and one `.npz` file** directly inside it. If you receive `Novak.zip`, extract it so the folder `Novak` appears just once. The game does not open ZIPs or search nested folders.

```text
students/submissions/
├── Novak/
│   ├── MujMozek.py
│   └── pokus_07.npz
└── Svoboda/
    ├── Auto.py
    └── vitez.npz
```

The file `MujMozek.py` must contain the class `MujMozek` that loads its own model `pokus_07.npz`. In the second team, the class `Auto` in `Auto.py` loads `vitez.npz`. The NPZ filename is flexible. Different teams may reuse filenames. Give each team a distinct folder name. Duplicate checks ignore case. If a team has several models, select one in a [custom YAML roster](../README.en.md#custom-rosters-and-duels) or keep only the chosen pair in the race folder.

### Before the start and during the race

1. Move practice entries and other classes out of `students/submissions/`. Check where the code came from. Each team runs in a separate process. For untrusted code, also use operating-system isolation.
2. Choose **Benchmark → TŘÍDA → KONTROLA** (Check). Compare team names, classes and models with the original submissions. Two agents can sometimes read matrices with identical keys. Confirm the origin of each NPZ even when the pair passes review. Click a row for details. Repeat the check after editing or replacing any file.
3. If all teams pass, press **START**. If only some pass, **VYNECHAT + START** (Skip and start) lets those teams race. Skipped teams appear in the CSV with status `DNS`.
4. Every car that starts keeps its number visible until the results appear, even if it stops. During the race, the mouse wheel and **PgUp / PgDn** page through the team list on the right only. Times use simulated seconds regardless of the training speed.
5. Find the CSV in `students/results/`. The `benchmark_order` column gives each car’s starting number, `rank` its finishing place, and `py_sha256` and `npz_sha256` the file digests. The `source` column shows `submissions` for pairs from team folders.

[Race rules and data handling](../../README.en.md) · [Custom YAML roster](../README.en.md#custom-rosters-and-duels)
