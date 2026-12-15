# Analýza: sestavování webů z balíčků Clown přes `clown/platform`

> **Stav: implementováno (2026-12).** Cílový stav z kapitoly 3 je hotový a
> vydaný; odchylky a nálezy z implementace jsou v
> [`PLATFORM_PLAN.md`](PLATFORM_PLAN.md) u jednotlivých fází. Popis
> současného stavu je v [`CMS_CORE_ARCHITECTURE.md`](CMS_CORE_ARCHITECTURE.md),
> postupy v [`POSTUPY.md`](POSTUPY.md). Odchylky od návrhu: `url-shortener`
> se na kostru nepřevádí (rozhodnutí 2026-12-15), admin frontend zůstal ve
> variantě A (build ve webu), front webu se dál sestavuje webpackem.
> Kapitoly 0–2 a 10 popisují stav **před** implementací a nechávají se jako
> záznam rozhodování.
> Dokument popisuje, jak sestavovat více webů (`clown-web`, `url-shortener`, …)
> nad sdílenou vrstvou, aby se v každém webu řešil **jen frontend** a
> administrace, Docker a build zůstaly na jednom místě. Navazoval na
> [`CMS_CORE_ARCHITECTURE.md`](CMS_CORE_ARCHITECTURE.md) ve stavu před
> platformou. Postup implementace je v [`PLATFORM_PLAN.md`](PLATFORM_PLAN.md).
>
> Revize: dokument byl pětkrát zkontrolován proti kódu a opraven (viz
> kapitola 10, poslední revize 2026-12-14). Tvrzení o současném stavu jsou
> ověřená proti repozitářům `clown-web`, `url-shortener`, `clown-core`,
> `clown-affiliate-shorturl`, `clown-api` a `clown-core-assets` a proti
> nainstalovaným verzím Nette DI, Nette Bootstrap, nettrine/orm a
> doctrine/migrations.

## 0. Zadání (co chceme dosáhnout)

Chceme provozovat více webů postavených na Clown CMS (dnes `clown-web` a
`url-shortener`, další přibudou) tak, aby se **v každém webu řešil jen
frontend**. Všechno ostatní má být jedno sdílené místo.

**Hlavní cíl je systém, který staví weby z balíčků**: změna se udělá jednou
v balíčku a rozšíří se do všech webů (rollout, 3.11). Body níže z toho
vycházejí.

**Co požadujeme**

1. **Web = jen balíčky + vlastní frontend.** Do projektu webu se táhnou
   balíčky; web sám neobsahuje kopii administrace ani infrastruktury.
2. **Administrace je vždy stejná a vychází z balíčku.** Web v ní nemá mít
   volnost. Design administrace (layout, styly, JS) je na jednom místě.
   Upravím-li například homepage administrace, upravím ji jednou a změna se
   dostane do všech webů.
3. **Docker je na jednom místě.** Přidám-li do Dockeru nový nástroj (nedávno
   phpMyAdmin), udělám to jednou a ne v každém projektu zvlášť.
4. **Měnit jde jen frontend.** Vzhled veřejné části si každý web řeší
   samostatně; to je jediné, v čem se weby mají lišit.

**Proč**

Dnes je druhý web kopie prvního a každá úprava administrace nebo Dockeru se
musí dělat dvakrát (kapitola 1). S každým dalším webem se práce násobí a
weby se rozcházejí. Cílem je, aby přidání webu bylo levné a údržba
administrace a infrastruktury nerostla s počtem webů.

**Kritéria úspěchu** (odvozená ze zadání)

- Změna administrace se dělá na jednom místě (core, platforma, assets) a do
  webů se dostane aktualizací balíčku. Změna Dockeru se dělá na jednom místě
  (`clown-dev`) a do webů se dostane aktualizací `clown-dev` (git pull). V obou
  případech bez zásahu do kódu webu.
- Vydaná změna balíčku se do všech webů dostane jedním příkazem
  (`clown rollout`, 3.11).
- Nový web vznikne z tenkého základu (`composer.json`, konfigurace, front) a
  nemusí kopírovat administraci, Docker ani build.
- Web nemůže administraci přebít ani změnit, jen ji nastavit (název, logo,
  zapnuté moduly).
- Weby mohou běžet vedle sebe na jednom vývojovém stroji.

**Přijatý kompromis**

Změna na jednom místě se do webů nedostane okamžitě. U administrace se vydá
nová verze balíčku a ve webech se spustí `composer update` a build assetů
(3.6); obojí udělá pro všechny weby `clown rollout` (3.11). U Dockeru se
aktualizuje `clown-dev` (git pull), `composer update` se ho netýká. Při vývoji to jde obejít
lokálním `path` repozitářem se symlinkem. V produkci je to vědomé vydání, takže
se administrace nerozbije všem webům najednou bez vědomí správce.

## 1. Výchozí stav (zjištěno v kódu)

- **Druhý web je kopie prvního.** `url-shortener` vznikl z `clown-web`. Z 51
  souborů sledovaných v `clown-web`, které existují i v `url-shortener`, je 46
  shodných byte-for-byte. Liší se jen `.gitignore`, `config/common.neon`
  (název a popis webu), front layout, front homepage a `style.css`.
  Shodné jsou admin presentery (Homepage, Log, Packages), `RouterFactory`,
  `SeedCommand`, `AssetManifestResolver`, `PackageCatalogService`,
  `webpack.config.js`, `assets/admin.js`, Dockerfiles, Makefile a
  `docker-compose.yml`. Každá oprava adminu se dělá dvakrát a weby se rozcházejí.
- **Weby nemohou běžet současně.** Mají stejný Makefile s
  `--project-name clownweb`, stejnou DB `clownweb_coreonly` a stejné porty (80,
  3307, 10000). Nový nástroj v Dockeru (např. phpMyAdmin) se proto přidává do
  každého webu zvlášť.
- **Admin je otevřený úpravám.** `Clown\Core\Template\OverridableTemplates`
  hledá šablonu nejdřív v `app/templates/override/` webu, a to i pro modul
  `Admin`. Web dnes přebíjí `Admin/@layout.latte` (fonty, výčet JS/CSS).
  Neplatí to jen pro šablony: `PresenterFactory` se nejdřív ptá mapování webu
  a teprve potom bere fallback z core (komentář v kódu to uvádí jako záměr),
  takže web přebíjí i presentery. Dashboard dnes nahrazuje vlastní třídou
  `App\Module\Admin\Homepage\HomepagePresenter`, totéž by šlo s jakoukoli
  admin stránkou.
- **Wiring adminu zůstává na webu.** Balíček „sám JS nikam nenapojuje“.
  Web proto drží `assets/admin.js` (import modulů z
  `@libormatejka/clown-core-assets` plus inicializace), TinyMCE pravidlo ve
  `webpack.config.js`, ruční `mapping:` v `doctrine.neon` pro každý addon,
  `extensions:` v `common.neon` a content providery.
- **Dashboard je přebitý.** Core má vlastní
  `Clown\Core\Admin\Homepage\HomepagePresenter`; web ho přebíjí verzí
  převzatou z collectorboy (karty Page/MediaLibrary/User/Log).
- **Stránky Log a Packages jsou ve webu**, i když entity `Log`/`LogType` jsou v
  core. `PackageCatalogService` (čte `composer.lock`) a obě menu providery
  (`LogAdminMenuProvider`, `PackagesAdminMenuProvider`) jsou také ve webu.
- **Stuby jsou zbytečné jen pro presentery z core.**
  `ClownCoreExtension::registerPresenterFallbacks()` registruje
  `PresenterFactory` s **pevným seznamem** presenterů z core a web pro ně
  stuby nemá. Mapování webu (`*: [App\Module, *, *\*Presenter]`) hledá jen v
  namespace `App`, takže presenter addonu (např. `Admin:AffiliateUrl`) se
  nenajde: žádný addon fallback nepřihlašuje. `CMS_CORE_ARCHITECTURE.md` o
  stubech ještě píše, je zastaralý.
- **Core ani addony nemají migrace.** Tři migrace ve webu vytvářejí
  osm tabulek (`media_library`, `menu`, `menu_item`, `page`, `user`,
  `login_attempt`, `log_type`, `log`). Všechny patří entitám z core, ale
  leží v `migrations/` webu. Každý nový web by je generoval znovu.
- **Neexistují role ani oprávnění.** Entita `User` nemá role a core nemá
  autorizátor (`IAuthorizator`, `isAllowed`). Každý přihlášený uživatel vidí
  všechny admin sekce.
- **Composer ignoruje `repositories` z balíčků**, bere je jen z root
  `composer.json`. Blok `repositories` (VCS URL) se proto opakuje v každém webu
  a nelze ho „zdědit“. Totéž platí o GitHub tokenu. Všechny balíčky jsou
  navíc na `dev-main`, takže `composer update` zvedne všechno na aktuální `main`.
- **Addon už nese vlastní admin.** Např. `clown-affiliate-shorturl` obsahuje
  presenter, formuláře, šablony, `AdminMenuProvider` (tag
  `clown.adminMenuItem`) a CRUD služby. Po registraci extension se propíše
  **jen položka menu**; samotný presenter se nenajde (viz výše). Doctrine
  mapping a runtime hook (`AffiliateUrlStartup::register()`) má podle komentářů
  v extension dělat web (`doctrine.neon`, `www/index.php`); `url-shortener` ale
  addon zatím nevyžaduje a `index.php` je shodný s `clown-web`, takže jde o
  plánovaný stav. Komentáře v addonech (`clown-gallery`, `clown-affiliate-shorturl`),
  že addon mapping zaregistrovat neumí, jsou zastaralé: nainstalovaný
  `nettrine/orm` (v0.10.1) má `Nettrine\ORM\DI\Helpers\MappingHelper`, který to
  umožňuje přímo z extension.
- **Addony mají natvrdo lokální cesty.** Šestnáct addonů má v `composer.json`
  `path` repozitáře `/clown-*` (`post` a `reviews` po čtyřech). Mimo stroj
  autora nejdou nainstalovat bez úprav; CI je proto za běhu nahrazuje `vcs`
  zdroji.

## 2. Předpoklady

- **Stávající weby (`clown-web`, `url-shortener`) lze smazat a postavit znovu.**
  Neobsahují data ani obsah, které by se musely migrovat. Z toho plyne:
  nemusí se řešit přechodné stavy ani zpětná kompatibilita a migrace balíčků
  mohou začít načisto (jedna počáteční migrace na balíček). Před smazáním je
  třeba vytáhnout, co je unikátní: front šablony a styly, branding z
  `common.neon`, dashboard z `HomepagePresenter` (pro core) a
  `PackageCatalogService` (pro platformu).
- **Produkční nasazení je mimo rozsah.** Řeší se samostatně. Platforma (nebo
  build admin bundlu ve variantách B/C, viz 3.6) musí umět dodat hotový admin
  bundle a spustit `migrate`; ve variantě A bundle builduje web. Způsob
  nasazení na tom nezávisí.
- **Jeden požadavek na nasazení platí vždy:** po `composer install/update` se
  při deployi maže `temp/cache`. V produkčním režimu Nette neověřuje změny
  souborů (`autoRebuild` kontejneru je jen v debug režimu) a část cache
  (Doctrine metadata, proxy, Latte, cache storage) na změně balíčků
  nezávisí (viz 3.3).

## 3. Cílový stav

### 3.1 Tři vrstvy

```
clown/core + addony (articles, gallery, taxonomy, …)   doména
  core: admin chrome, dashboard, Log stránka, migrace core, autorizace,
        tag pro presentery addonů
  addon: entita, admin entity, migrace, doctrine mapping a runtime hook
         (registruje si je sám), extra.clown
        ▲
clown/platform                                          NOVÉ: knihovna / „distribuce“
  ├─ discovery addonů (Bootstrap, čte extra.clown z composeru)
  ├─ PackageCatalogService + stránka Balíčky
  └─ RouterFactory, obecný SeedCommand, AssetManifestResolver
        ▲
web (clown-web, url-shortener, …)                       vzniká ze skeletonu
  ├─ composer.json                výběr addonů + clown/platform
  ├─ config/site.neon             název, DB, branding, zapnuté addony
  ├─ assets/front                 front styly a skripty
  └─ app/templates/override/Front front šablony

clown-dev (samostatný repozitář, mimo composer)         Docker
  ├─ sdílený stack: proxy, MariaDB, phpMyAdmin
  ├─ php image, nginx šablona, compose fragment pro web
  └─ wrapper `clown` (init, up, build …)
```

**Pravidlo:** co by bylo v dalším webu stejné, patří do platformy, core nebo
`clown-dev`. Web smí obsahovat jen to, co se mezi weby liší. Admin konkrétní
entity zůstává v balíčku té entity.

### 3.2 Kde co žije

| Věc | Kde | Poznámka |
|---|---|---|
| Entita, služby, migrace | balíček addonu | Addon nese i vlastní migrace. |
| Doctrine mapping a runtime hook addonu | balíček addonu (jeho extension) | Registruje si je sám, viz 3.3. |
| Admin presenter, formuláře, šablony entity | balíček addonu | Presenter se přihlásí tagem z core (viz 3.3). |
| Admin chrome, sdílené komponenty (CRUD, DataGrid, form renderer) | `clown/core` | Jediná páka na jednotný vzhled adminu. |
| Tag pro presentery addonů | `clown/core` | Rozšíření `PresenterFactory` fallbacků o presentery, které přihlásí addony. |
| Dashboard | `clown/core` | Nahradí současný minimální dashboard verzí z webu. Karty přidávají addony přes nový tag (např. `clown.dashboardWidget`). |
| Stránka Log aktivit | `clown/core` | Entity `Log`/`LogType` a subscriber už v core jsou. |
| Migrace entit core | `clown/core` | Dnes leží ve webu. |
| Autorizace (role, oprávnění per modul) | `clown/core` | Neexistuje, viz 3.5. |
| Discovery addonů (extensions, migrace, opt-out, pozice menu) | `clown/platform` | Nově, viz 3.3. |
| `PackageCatalogService` a stránka Balíčky | `clown/platform` | Je to introspekce nainstalovaných balíčků, tedy téma discovery. |
| `RouterFactory`, obecný `SeedCommand`, `AssetManifestResolver` | `clown/platform` | Dnes shodné v obou webech. |
| Zdroje admin JS/CSS core a webpack preset | `clown-core-assets` | Viz 3.6. |
| Admin JS addonu | balíček addonu (`assets/admin/`) | Deklaruje `extra.clown.adminEntry`, do bundlu se zapojí generovaným entry (3.6). |
| Docker: php image, nginx šablona, compose fragment, wrapper `clown` | `clown-dev` | Aktualizuje se přes git (checkout `clown-dev`), ne přes composer (viz 3.8). |
| Sdílená dev infrastruktura (proxy, DB, phpMyAdmin) | `clown-dev` | Běží jednou pro všechny weby. |
| Front presentery, šablony a assety | web | Design je právě to, co se liší. |
| Branding, název, DB, volba addonů | web (`config/site.neon`) | |

### 3.3 Co si addon registruje sám a co dělá discovery

**Addon si registruje sám** (ve své `CompilerExtension`), takže to nemusí
dělat web ani platforma:

- **Doctrine mapping** přes `Nettrine\ORM\DI\Helpers\MappingHelper::of($this)->addAttribute(...)`.
  Volat v `beforeCompile()`, protože helper potřebuje už vytvořený mapping
  driver. Odpadá ruční `mapping:` v `doctrine.neon` i klíč `entities` v
  `extra.clown`.
- **Runtime hook** (např. `AffiliateUrlStartup::register()`) přes `addSetup` na
  službě `application.application` v `beforeCompile()`. Odpadá úprava
  `www/index.php`.
- **Presenter** přihlášený tagem z core (např. `clown.presenterFallback`
  s hodnotou plného názvu presenteru: `Admin:AffiliateUrl`,
  `Api:MediaLibrary`), ze kterého `ClownCoreExtension` poskládá fallbacky
  `PresenterFactory` spolu s pevným seznamem presenterů z core. Tag funguje
  pro **libovolný modul**, ne jen pro `Admin`: presentery addonů existují i
  mimo admin (např. `Clown\Api\MediaLibrary\MediaLibraryApiPresenter` v modulu
  `Api`). Pro moduly mimo `Admin` může web presenter addonu přebít vlastní
  třídou, ale nemusí. Pro `Admin` to nesmí (3.4).

Mapping a runtime hook je třeba před implementací ověřit prototypem
(kapitola 9), zatím neověřeno spuštěním.

**Discovery v platformě** se tím zúží na to, co addon sám neudělá:

1. přečte `vendor/composer/installed.json`,
2. seřadí addony podle grafu závislostí (z jejich `require`),
3. zaregistruje jejich DI extensions,
4. přidá složky migrací a vlastní `Comparator` (3.7),
5. vynechá addony vypnuté v konfiguraci webu a aplikuje přepis pozic menu.

**Discovery nemůže být běžná DI extension.** Nette při kompilaci vyhodí
`DeprecatedException`, když extension během kompilace přidá další extensions
(ověřeno v `Nette\DI\Compiler`). Discovery proto běží v `Bootstrap`, přes
`Configurator::onCompile` (volá se před kompilací) nebo jako vygenerovaný neon
soubor.

**Sekce `platform` v `site.neon` potřebuje vlastní extension.** Nette při
kompilaci vyhodí `InvalidConfigurationException` na každou sekci
konfigurace, ke které neexistuje extension („Found section … but
corresponding extension is missing“). Discovery proto musí jako první
zaregistrovat extension s názvem `platform`, a teprve potom extensions addonů.
Totéž platí pro sekce addonů (např. `affiliateShortUrl:`), které discovery
přidá do kontejneru.

**Název extension je součástí `extra.clown`.** V Nette dostává extension název
při registraci a podle něj se hledá její sekce v konfiguraci (dnes to web píše
ručně: `extensions: affiliateShortUrl: Clown\…\ClownAffiliateShortUrlExtension`).
Z třídy extension se název odvodit nedá, proto ho addon deklaruje výslovně
klíčem `name`. Je to veřejný kontrakt addonu: web podle něj pojmenovává sekci
v `site.neon` a stejný název používá klíč `platform.addons` pro zapnutí a
vypnutí. Přejmenování je proto nekompatibilní změna. Název musí být unikátní
napříč addony (Nette kontroluje i shodu bez ohledu na velikost písmen) a
discovery při kolizi skončí chybou. Odvozování názvu z názvu balíčku podle
pevné konvence je horší, protože by se kontrakt skrýval v konvenci.

Addon deklaruje v `composer.json` jen to, co z kódu nejde odvodit:

```json
{
  "extra": {
    "clown": {
      "name": "affiliateShortUrl",
      "extension": "Clown\\AffiliateShortUrl\\DI\\ClownAffiliateShortUrlExtension",
      "migrations": {
        "namespace": "Clown\\AffiliateShortUrl\\Migrations",
        "path": "migrations"
      },
      "adminEntry": "assets/admin/index.js"
    }
  }
}
```

Závislosti mezi addony se neduplikují v `extra.clown`, graf se bere z
`require` v `installed.json`. Klíč `adminEntry` je volitelný a týká se jen
addonů s vlastním admin JS (viz 3.6).

Instalace není totéž co zapnutí: addon se po `composer require` zapne
automaticky, ale web ho může vypnout. Citlivé addony (`api`, `webmcp`, `ai`)
by měly být do zavedení autorizace (3.5) ve výchozím stavu **vypnuté** a web
je musí zapnout výslovně.

```neon
# config/site.neon
platform:
	web:
		name: 'BatBoy.cz'
	addons:
		taxonomy: off        # nainstalovaný tranzitivně, web ho nechce v adminu
		api: on              # citlivý addon, výchozí je off
	admin:
		menuPositions:
			AffiliateUrl: 20 # přepis pevné pozice z addonu
```

**Invalidace cache kontejneru.** Discovery znamená, že každá změna balíčků musí
zneplatnit zkompilovaný kontejner (`temp/cache`). Composer skripty z
nainstalované závislosti se u root projektu nespouštějí (běží jen skripty
root `composer.json` a pluginů), takže `post-autoload-dump` v platformě
nestačí. Spolehlivější je předat hash `installed.json` do `Configurator` jako
statický parametr (počítat při každém požadavku, stačí `filemtime`). Statické
parametry jsou součástí cache klíče kontejneru, takže změna balíčků vyrobí
nový kontejner i v produkčním režimu, kde Nette soubory jinak nekontroluje.
(Klíč obsahuje i vlastní kontrolu změny po `composer update`, která sleduje
čas změny jednoho souboru composeru. Na tu se nespoléhá.)
Na tomto klíči ale nezávisí další cache (Doctrine metadata, proxy, Latte,
cache storage), proto platí požadavek z kapitoly 2: při deployi smazat
`temp/cache`.

### 3.4 Zamčení adminu

`OverridableTemplates` / `TemplateOverrideResolver` dostane allowlist, např.
`clownCore.overridable: [Front/*]`. Pokus o override pod `Admin/` v debug režimu
spadne, v produkci se ignoruje. Protože weby vznikají znovu (kapitola 2), může
allowlist platit od první verze platformy. Jediný kontrolovaný únik je branding
přes konfiguraci (logo, akcentní barva přes CSS proměnné, název).

Potřebuje-li web vlastní admin sekci, vyrobí se z ní addon, ne kód ve webu.

**Zamčení presenterů.** Allowlist šablon nestačí. `PresenterFactory` dnes
nejdřív zkouší mapování webu a fallback z core bere až po něm, takže web může
admin presenter nahradit vlastní třídou (dnes to dělá u `Admin:Homepage`).
Aby web admin nepřebil, musí se pořadí pro modul `Admin` obrátit: nejdřív
fallbacky z core a addonů, mapování webu se pro `Admin` nepoužije vůbec.
Mapování webu zůstane pro `Front` a další moduly webu i addonů (např. `Api`),
kde má web přednost: smí presenter addonu přebít, ale nemusí. Pravidlo
„addon před webem“ platí jen pro `Admin`.
Tím se zároveň vynutí pravidlo „vlastní admin sekce = addon“.

### 3.5 Autorizace (nová práce v core)

Dnes nejsou role ani oprávnění. Do administrace budou chodit i další lidé než
správce webu, takže autorizace je **podmínkou před zpřístupněním adminu
dalším uživatelům** a před zapnutím citlivých addonů. Je to samostatný kus
práce v core, ne jen konfigurace.

**Rozhodnuto: dvě role.**

- **`admin`** vidí a smí všechno: správu uživatelů, Log aktivit, stránku
  Balíčky, nastavení a citlivé addony (`api`, `webmcp`, `ai`).
- **`editor`** smí obsah (stránky, menu, média a content addony), ale ne
  uživatele, Log, Balíčky ani nastavení.

Jemnější model (např. redaktor jen pro články) se přidá později bez přepisu,
protože oprávnění deklaruje každý modul.

**Návrh řešení:**

- role na entitě `User` (dnes žádnou nemá) a autorizátor v core postavený na
  `Nette\Security\Permission`,
- každý modul administrace deklaruje, jakou roli vyžaduje. Nejpřirozenější je
  rozšířit `AdminMenuItem` o povinnou roli, takže addon nese i vlastní
  oprávnění a web nic nepřidává (admin patří do balíčku),
- kontrola se dělá v `AdminPresenter`, tedy při každém požadavku na
  presenter. Skrytí položky v menu nestačí, musí se hlídat i přímé volání
  adresy,
- identita se dnes vytváří na čtyřech místech s prázdným polem rolí
  (`PasswordAuthenticator`, `TwoFactorPresenter`, `UserPresenter` a přihlášení
  přes Google OAuth). Role musí vždy projít všemi, nejlépe přes jednu
  společnou továrnu na identitu,
- správa uživatelů smí vytvořit a změnit jen `admin`. Poslední `admin` si
  nesmí odebrat roli ani se smazat, jinak by se web zamkl,
- první uživatel vytvořený seedem je `admin`,
- změny rolí jdou do Logu aktivit (audit už core má), dvoufázové přihlášení
  (`Admin:TwoFactor`) také.

Do zavedení autorizace platí výchozí „vypnuto“ pro citlivé addony (3.3).

### 3.6 Admin frontend: kde se sestavuje

Tailwind musí při buildu skenovat šablony **všech nainstalovaných addonů**.
Web to dnes řeší explicitním `@source` na `vendor/clown/core/src/**`
(`assets/admin/css/tailwind.css`). Stačí ho zobecnit na `vendor/clown/**`
a Tailwind skenuje právě to, co je nainstalováno (explicitní `@source`
funguje i pro cesty ve `vendor`). `clown-core-assets` je záměrně „bez
site-specific `@source` cest“, protože cesta je relativní k umístění CSS
souboru. Zůstane proto v jednořádkovém shimu webu, nebo ji preset v
`node_modules` může nést, pokud se při implementaci ověří, že relativní cesta
funguje i při symlinkované (`path`) instalaci. Sada addonů tak
už není pro build překážka. Varianty:

| Varianta | Jak | Plus | Minus |
|---|---|---|---|
| **A. Preset v `clown-core-assets`, build ve webu** | Admin entry (`admin.js`) a webpack konfigurace se přesunou do `clown-core-assets` jako hotový preset. Web dělá `npm run build` s presetem a jednou obecnou `@source` cestou. | Nejlevnější. Web přestane psát wiring, Tailwind skenuje jen jeho addony. Žádný nový build systém. | Web dál potřebuje Node a build admina. Admin CSS se mezi weby liší sadou tříd (podle addonů), vizuálně je admin stejný. |
| **B. Jeden hotový bundle z CI** | Samostatný build (CI platformy nebo build repozitář) sestaví admin proti všem addonům a vydá výstup jako `dist/` v composer balíčku nebo release artefakt. | Web admin vůbec nebuilduje a nepotřebuje Node pro admin. Admin je v každém webu stejný. | Větší CSS (třídy addonů, které web nepoužívá). Potřeba cesta, jak se bundle dostane do `www/`. Další artefakt k verzování. |
| **C. Hybrid** | Preset z A, ale build centrálně jako v B. | Zdroje zůstávají v `clown-core-assets`, výstup je jednotný. | Součet složitosti obou. |

**Varianta A je kompromis vůči zadání.** Zadání chce, aby web nemusel nic
kopírovat ani dělat kolem administrace. Varianta A odstraní kopírovaný
wiring, ale build admina se dál spouští v každém webu. Plně splní zadání až B
nebo C.

**JS addonů.** Tailwind není jediný problém: addony mají vlastní admin JS
(např. `GalleryManager.js` v samostatném npm balíčku
`@libormatejka/clown-gallery-assets`) a nic je s composer balíčkem
nespojuje. `clown/gallery` na svůj npm balíček neodkazuje a `clown-web` ho
nemá v `package.json`. Web by musel synchronizovat dva správce balíčků a
zapojovat JS ručně, tedy wiring ve webu, který se má odstranit. Návrh:

- admin JS addonu žije **v jeho composer balíčku** (`assets/admin/`),
  samostatné npm balíčky `clown-*-assets` pro admin se do addonů sloučí,
- addon deklaruje vstup v `extra.clown.adminEntry`,
- discovery z `installed.json` vygeneruje entry (např. `admin-addons.js`),
  který importuje vstupy nainstalovaných addonů přímo z `vendor/clown/*`,
- sdílené závislosti (jQuery, TinyMCE, Nette forms) dodává preset, addon je
  jen očekává,
- inicializace je podmíněná přítomností prvku v DOM, stejně jako dnes u
  `MediaModal`.

**Kdo a kdy entry vygeneruje.** Discovery běží v PHP při kompilaci kontejneru,
kdežto webpack běží v Node kontejneru a entry musí existovat předem. Platforma
proto dodá konzolový příkaz (např. `clown:assets:entry`), který entry
vygeneruje do ignorovaného souboru (např. `assets/.generated/admin-addons.js`).
Pořadí buildu je:

1. `composer install` (vendor musí existovat),
2. `clown:assets:entry`,
3. `npm run build`.

Příkaz používá stejnou třídu pro určení zapnutých addonů jako discovery v
`Bootstrap` (instalované addony z `installed.json` bez těch, které `site.neon`
vypíná), jinak by se do bundlu dostal JS vypnutého addonu. Nepotřebuje
databázi. Wrapper `clown` v `clown-dev` ho volá v úkolu `build` před
`npm run build`; stejné pořadí platí v CI. Node kontejner má namountovaný celý
projekt včetně `vendor` (`./../:/srv` v compose) a žádný assets balíček
nemá vlastní npm závislosti, takže import z `vendor/clown/*` projde.

Vyžaduje to jen webpack, který umí importovat z `vendor`; žádný druhý správce
balíčků. Alternativa: ponechat npm balíčky a generovat navíc seznam do
`package.json`, což drží dva správce. Dynamický import podle `data-` atributů
v šablonách je volitelné rozšíření pro menší bundle. `reviews-assets` je front
JS, který si zapojuje web podle potřeby, protože front je jeho doména.

**Rozhodnuto:** začít variantou A, která okamžitě odstraní duplicitní wiring.
O přechodu na B/C rozhodnout po krátkém spiku (velikost CSS, způsob doručení
do `www/`). `clown/platform` je PHP balíček a nemá obsahovat Node toolchain.

### 3.7 Migrace

- Core i každý addon dostane vlastní `migrations/` s jednou počáteční
  migrací vygenerovanou ze svých entit (bez historie ze stávajících webů).
- **Řazení.** Výchozí `AlphabeticalComparator` v `doctrine/migrations` dělá
  `strcmp` nad celým názvem třídy **včetně namespace**, ne podle časové značky.
  Bez zásahu by migrace `Clown\Gallery\…` běžely před `Clown\Taxonomy\…` a cizí
  klíče by selhaly. Platforma proto nastaví vlastní `Comparator`
  (nettrine/migrations má volbu `comparator`), který řadí podle časové značky v
  názvu třídy bez namespace a při shodě podle celého názvu. Časové značky
  počátečních migrací musí odpovídat grafu závislostí (core před taxonomy
  před gallery apod.). Týká se to jen počátečních migrací, které vzniknou
  najednou v kroku 2 a stačí je vygenerovat v pořadí grafu. Pozdější
  migrace dostávají časovou značku v pořadí, v jakém se píšou, a to
  odpovídá skutečné závislosti. Řazení podle balíčku by pozdější změny
  naopak rozbilo.
- Web při deployi spouští `migrate`. `schema-tool:create` a `schema-tool:update`
  v Makefile odpadají.
- Počáteční migrace jsou po vzniku prvního produkčního webu **zmrazené**. Dál
  se jen přidávají nové.

### 3.8 Docker

Docker žije celý v samostatném repozitáři `clown-dev` a **neaktualizuje se přes
composer**. Důvod: `composer install` už musí běžet v kontejneru, takže image
a compose z `vendor` nemohou existovat dřív, než je potřeba (slepice a vejce).

`clown-dev` obsahuje:

- sdílený stack: reverzní proxy (Traefik), MariaDB, phpMyAdmin. Běží
  jednou pro všechny weby,
- php image (nginx a php-fpm v jednom kontejneru) a node image,
- compose fragment pro web a wrapper `clown` (init, up, build …).

Každý web má jen vlastní `php` kontejner v sdílené síti a je dostupný jako
`clown-web.localhost`, `url-shortener.localhost`. Web sám žádný
`docker-compose.yml` nemá. Nginx je ve stejném kontejneru jako php-fpm,
protože Traefik neumí FastCGI a samostatný kontejner `php` by v sdílené síti
kolidoval jménem s `php` dalších webů. Node se spouští jen na build
(`clown build`, `clown exec node`). Nový nástroj (Mailpit, Redis…) se přidá
do stacku jednou. **Rozhodnuto:** změna se do webů dostane aktualizací
checkoutu `clown-dev` (git pull); image se staví z checkoutu, ne z registry.
Composer se toho netýká.

Úkoly uvnitř kontejneru (`migrate`, `seed`, `addons:list`, `clown:assets:entry`)
jsou konzolové příkazy v platformě (`bin/console`). Wrapper `clown` v
`clown-dev` je jen zavolá. Úkol `build` spouští `clown:assets:entry` a
potom `npm run build` (3.6).

**Databáze ve sdíleném stacku.** Každý web potřebuje vlastní databázi a
uživatele. Dnes je název databáze pevný (`clownweb_coreonly`). Úkol `init`
wrapperu `clown` proto databázi a uživatele pro web vytvoří (název z názvu
adresáře webu) a údaje zapíše do `config/local.neon` jako
`parameters.doctrine.*`. Ten oba weby už načítají a je v jejich `.gitignore`.

### 3.9 Distribuce a verzování

- **Semver tagy jsou podmínka**, ne závěrečný krok. **Rozhodnuto:** `0.x`
  od `0.1.0` do dokončení platformy, potom `1.0.0`. Závislosti mezi balíčky
  a ve webech jsou `^0.1` apod.; protože `^0.1` povolí jen `0.1.*`,
  nekompatibilní změna se vydá jako další minor (`0.2.0`) a závislosti
  v addonech a webech se zvednou spolu s ní. Opravy a zpětně kompatibilní
  rozšíření jdou jako patch (`0.1.1`). Pořadí vydání: core, pak addony
  v pořadí grafu závislostí (po změně `*@dev` na verzi), nakonec weby. Bez nich je
  „release platformy = `composer update clown/platform`“ nepředvídatelný,
  protože se zvedne vše na aktuální `main`. Musí být hotové před discovery.
  Týká se to i npm balíčků: `clown-core-assets` a další `clown-*-assets` jsou
  dnes závislosti `github:…#master`, takže se musí taky označit tagem (nebo
  admin JS addonů sloučit do jejich composer balíčků, viz 3.6).
- Jeden privátní composer zdroj (Private Packagist, Satis nebo GitHub Packages)
  místo opakovaných VCS bloků a tokenů ve webech.
- Lokální vývoj přes `path` repozitáře patří do konfigurace vývojáře, ne do
  `composer.json` balíčků. Balíček má v `repositories` jen `vcs` zdroje
  svých `clown/*` závislostí z GitHubu (pojmenované `"name": "clown/…"`).
  Pro vývoj proti lokálnímu checkoutu si vývojář udělá necommitovaný
  `composer.dev.json` (v `.gitignore`) a přepíše v něm zdroj na `path`:

  ```bash
  cp composer.json composer.dev.json
  COMPOSER=composer.dev.json composer config repositories.clown/core path ../clown-core
  COMPOSER=composer.dev.json composer update
  ```

  CI si zdroje nastavuje samo z `require` a na `repositories` nezávisí.

### 3.10 Nový web a skeleton („základní web“)

`composer create-project clown/web-skeleton`: `composer.json`,
`config/site.neon`, `app/Bootstrap.php`, front šablony, front assety. Skeleton
musí zůstat tenký, protože se po vytvoření s platformou nesynchronizuje.

**Skeleton je „základní web“, ze kterého se dělají kopie. Platforma je
knihovna, která se nekopíruje, ale instaluje.** Kopie webu tedy nesmí nést
sdílený kód: obsahuje jen to, co se mezi weby liší (výběr addonů, konfigurace,
front). Opravy administrace, routeru, seedu i discovery se do webu dostanou
aktualizací `clown/platform`, ne úpravou kopie.

**Proč samostatný balíček.** Jeden composer balíček nemůže být zároveň
nainstalovaná knihovna (`type: library`) a šablona pro `create-project`
(`type: project`). „Základní web“ proto nemůže být uvnitř `clown/platform`,
ale je samostatný `clown/web-skeleton`. Odchyluje se to od původní představy
„základní web vznikne v `clown/platform`“; zadavatel s tím souhlasí (rozhodnuto,
kapitola 8).

**Skeleton je spustitelný web.** Provozuje se přes `clown-dev` (Docker) jako
každý jiný web a slouží i jako **integrační prostředí**: CI ho staví proti
aktuálním verzím všech balíčků a ověřuje, že vše spolu funguje. Při vývoji
si skeleton natahuje lokální clown projekty přes `path` repozitáře
v necommitnuté vývojářské konfiguraci (viz 3.9), takže změnu v balíčku vidíte
okamžitě.

Protože weby vznikají znovu (kapitola 2), není skeleton poslední krok, ale
**akceptační test platformy**: co v něm po sestavení zůstane navíc, patří do
platformy nebo core. `clown-web` a `url-shortener` se z něj postaví znovu a
staré repozitáře se smažou.

### 3.11 Rollout: jedna změna do všech webů

Kvůli tomuto kroku celá platforma vzniká. Cesta změny z balíčku do webů:

1. **Vývoj.** Změna se dělá v balíčku. Web nebo skeleton ji vidí okamžitě
   přes lokální `path` repozitář se symlinkem (konfigurace vývojáře, 3.9).
2. **Vydání.** Po průchodu CI se balíček otaguje (semver, 3.9). Addony,
   kterých se změna týká, CI testuje proti nové verzi core.
3. **Rollout.** `clown rollout` v `clown-dev` projde seznam webů a v každém
   spustí `clown update`:
   - `composer update 'clown/*'` (v rámci povolených verzí v `composer.json` webu),
   - smazání `temp/cache` (kapitola 2),
   - `migrate` (3.7),
   - build assetů (`clown:assets:entry` a `npm run build`, 3.6),
   - smoke test webu.

   Při chybě se web přeskočí a na konci se vypíše souhrn. Weby, které se
   neaktualizovaly, zůstávají na předchozí verzi, protože se mění jen
   `composer.lock`.
4. **Commit.** Změněný `composer.lock` každého webu se commitne; produkční
   nasazení ho převezme (mimo rozsah, kapitola 2).

Seznam webů je lokální soubor v `clown-dev` (mimo git), protože weby žijí
v různých adresářích. Weby, které nemají dostávat změny automaticky
(například jiná hlavní verze core), se z rolloutu vynechají v seznamu nebo
omezením verze v `composer.json`.

Rollout potřebuje tagy (fáze 2), migrace v balíčcích (fáze 4) a build bez
wiringu ve webu (fáze 6). Bez nich může `composer update` web rozbít.

## 4. Plusy

- Jedno místo pro admin, build a Docker: oprava administrace se dělá jednou a
  dostane se do všech webů přes `composer update`, oprava Dockeru jednou v
  `clown-dev`.
- Admin se nemůže rozejít: override je zamčený a wiring je sdílený.
- Nový web je `composer create-project` plus front; nový addon je
  `composer require`.
- Weby mohou běžet vedle sebe, nástroje v Dockeru se přidávají jednou.
- `clown/core` zůstává nezávislé jádro, které nezná Docker, build ani
  sestavení aplikace.
- Navazuje na existující základ (registry a tagy v core, admin v addonech,
  fallback `PresenterFactory`, `MappingHelper` v nettrine), nepřepisuje se od
  nuly.
- Addon si doctrine mapping a runtime hook registruje sám, takže discovery
  v platformě je malé a snadno se ladí.
- Protože se weby staví znovu, odpadá kompatibilita a přechodné stavy.

## 5. Minusy a rizika

1. **Schéma DB.** Po `composer require` se entita okamžitě namapuje, ale
   tabulka neexistuje. Bez migrací v balíčku nebo s `schema-tool:update` hrozí
   500 nebo ztráta dat. Riziko se netýká jen addonů: ani core dnes migrace
   nemá. *Mitigace:* 3.7.
2. **Oprávnění neexistují.** Každý přihlášený uživatel vidí všechny sekce všech
   zapnutých addonů, nový addon znamená nový prostor pro útok. *Mitigace:*
   výchozí „vypnuto“ pro citlivé addony, autorizace v core se dvěma rolemi
   (3.5), která je samostatná a nezanedbatelná práce.
3. **Frontend assety jsou nejtěžší část.** PHP se registruje automaticky, ale
   admin šablony addonů používají Tailwind třídy a addony mají vlastní JS
   (`gallery-assets`, `ai-assets`). CSS a JS se musí přebuildit pro každou
   sadu addonů. *Mitigace:* varianty v 3.6, zobecněný `@source` na
   `vendor/clown/**`.
4. **Pořadí a závislosti extensions.** Registry se skládají v `beforeCompile()`
   a addony na sobě závisí. Discovery musí řadit podle grafu, jinak vznikají
   těžko diagnostikovatelné chyby. Neviditelná registrace se hůř ladí.
   *Mitigace:* konzolový příkaz `addons:list` v platformě, invalidace cache
   podle `installed.json` a mazání `temp/cache` při deployi (3.3, kapitola 2).
5. **Jednotný admin se nezajistí sám od sebe.** Každý addon má vlastní `.latte`.
   Bez sdílených komponent v core se admin rozejde uvnitř balíčků. *Mitigace:*
   generický CRUD, form renderer a DataGrid šablona v core jako povinná cesta.
6. **Menší kontrola webu.** Pevné `position` v menu addonů se srážejí.
   *Mitigace:* přepis pozic v konfiguraci (3.3).
7. **Verzování a kompatibilita.** S 19 repozitáři se změna API core dotkne všech
   addonů. *Mitigace:* semver s kontraktem core (`^1`), CI s testy addonů proti
   core.
8. **Skeleton zastarává.** Po vytvoření webu se s ním nesynchronizuje.
   *Mitigace:* držet ho tenký, logiku mít v platformě.
9. **Údržba.** Vzniká nový balíček s vlastním CI, release procesem a
   dokumentací. Jedna chyba v platformě se projeví ve všech webech najednou.
10. **Docker mimo web a mimo composer.** `clown-dev` je samostatný repozitář,
    takže nový vývojář musí nainstalovat navíc `clown-dev` a jeho aktualizace
    se dělá odděleně od `composer update`.
11. **Zmrazené počáteční migrace.** Špatně navržená počáteční migrace se po
    prvním produkčním webu dá opravit jen další migrací. *Mitigace:* počáteční
    migrace pečlivě zrevidovat před prvním produkčním nasazením.

## 6. Zvažované alternativy

| Alternativa | Proč ne |
|---|---|
| Dál kopírovat web jako šablonu / fork **se sdíleným kódem** | To je současný stav a důvod této analýzy: 46 z 51 souborů je kopie. Kopie webu je v pořádku, pokud nenese sdílený kód (skeleton, viz 3.10). |
| Všechno do `clown/core` | Porušilo by nezávislost core, které by začalo znát Docker a build. |
| Monorepo se všemi weby | Balíčky už jsou samostatné repozitáře a weby se nasazují odděleně. Přepis by stál víc než přínos. |
| Admin jen v platformě, ne v addonech | Addon s entitou by pak bez zásahu do platformy nešel použít. Admin entity patří k entitě. |
| Auto-discovery bez opt-outu | Tranzitivní addony by bez vědomí webu přidávaly sekce do adminu. |

## 7. Postup (od nejmenšího rizika)

Podrobný postup s checkboxy je v [`PLATFORM_PLAN.md`](PLATFORM_PLAN.md) a je
autoritativní; tady je jen přehled. Weby se staví znovu (kapitola 2), takže
není co migrovat. Fáze 1–4 jsou podmínkou platformy; fáze 8 ověřuje celek.

1. **`clown-dev`:** sdílený stack, Docker pro weby a `init` s vlastní databází
   pro každý web (3.8). Nezávislé na ostatních fázích, nejlevnější krok, který
   okamžitě vyřeší kolizi portů a phpMyAdmin.
2. **Semver tagy a CI** u všech balíčků včetně npm `clown-*-assets` (3.9).
   Privátní composer zdroj se může odložit (kapitola 8).
3. **Core:** dashboard a stránka Log přesunuté z webu, tag pro dashboard widgety,
   tag pro presentery addonů, obrácené pořadí `PresenterFactory` pro modul
   `Admin` (3.4), zamčení šablon a autorizace se dvěma rolemi (3.5). Autorizace
   je podmínkou před přístupem dalších uživatelů do adminu a před zapnutím
   citlivých addonů. Zamčení adminu se smí dostat do `main` až po zavedení
   verzí ve webech (krok 2): `clown-web` na `dev-main` dnes přebíjí admin
   layout a po `composer update` by v debug režimu spadl.
4. **Migrace v core a addonech** (3.7), včetně počátečních migrací a vlastního
   `Comparator`. Generují se až po přidání role na `User` (krok 3), aby je
   počáteční migrace jádra obsahovala.
5. **`clown/platform`:** prototyp na `clown-affiliate-shorturl`, potom
   discovery v `Bootstrap` (extensions, složky migrací, opt-out a „výchozí
   vypnuto“ pro citlivé addony, přepis pozic menu, příkaz `clown:assets:entry`,
   invalidace cache), `PackageCatalogService` a stránka Balíčky,
   `RouterFactory`, obecný `SeedCommand`, `AssetManifestResolver`. Doctrine
   mapping a runtime hook si řeší addon ve své extension.
6. **Admin frontend:** varianta A (preset v `clown-core-assets`, 3.6) včetně
   zapojení admin JS addonů z jejich composer balíčků, potom spike a
   rozhodnutí o B/C.
7. **Skeleton** `clown/web-skeleton` (3.10).
8. **Znovu postavit `clown-web` a `url-shortener`** ze skeletonu a staré
   repozitáře archivovat. Co v nich po sestavení zbude navíc, patří do
   platformy nebo core. Přidat `clown update` a `clown rollout` (3.11) a
   ověřit celý cyklus: změna v core → tag → rollout do obou webů.
9. **Dokumentace a úklid.**

## 8. Otevřené otázky a rozhodnutí

Stav: **rozhodnuto** (potvrzeno zadavatelem) nebo **doporučení** (navržená
výchozí volba, čeká na potvrzení). Žádná z otevřených otázek nebrání
krokům 1–4 z kapitoly 7.

| Otázka | Stav | Volba | Důvod |
|---|---|---|---|
| Rozsah autorizace | rozhodnuto | Dvě role (`admin`, `editor`), viz 3.5. | Do adminu budou chodit další lidé; jemnější model jde přidat později bez přepisu. |
| Kde vznikne „základní web“ | rozhodnuto | Samostatný `clown/web-skeleton` (3.10). | Jeden composer balíček nemůže být zároveň knihovna a šablona projektu. Zadavatel souhlasí; původní představa „v `clown/platform`“ se opouští. Platforma zůstává knihovnou se vším sdíleným kódem, skeleton je jen malá šablona nového webu. |
| Doručení Dockeru webům | rozhodnuto | Build z checkoutu `clown-dev` (git pull). | Nejjednodušší a pro lokální vývoj stačí. Publikovaný image potřebuje registry a CI, což dává smysl až při produkčním nasazení v Dockeru (mimo rozsah). Lze změnit později (3.8). |
| Má mít `clown/platform` povinně všechny addony? | rozhodnuto | Core plus infrastrukturní addony (cache, revisions, front-extras), content addony si web vybírá. | Web nemá tahat addony, které nepoužívá. |
| Kde žije admin JS addonů | rozhodnuto | V composer balíčku addonu, samostatné npm `clown-*-assets` pro admin se sloučí (3.6). | Odpadá druhý správce balíčků. Alternativa: ponechat npm balíčky a generovat seznam do `package.json`. |
| Varianta admin bundlu | rozhodnuto | Začít variantou A (preset v `clown-core-assets`), o B/C rozhodnout po spiku (3.6). | Je to levný první krok, který nic neuzavírá. |
| Privátní composer zdroj | rozhodnuto | Odložit. Skeleton jednou zkopíruje blok `repositories` a token se řeší jednou. | Skutečný privátní zdroj (Private Packagist, Satis nebo GitHub Packages) se vyplatí, až bude webů víc. Veřejná Packagist distribuce je u licence `proprietary` a privátních repozitářů nepravděpodobná. |
| Schéma verzí | rozhodnuto | `0.x` od `0.1.0`, po dokončení platformy `1.0.0` (3.9). | Fáze 3–6 přinesou několik nekompatibilních změn API core; `0.x` to říká otevřeně. |
| Jak rozšířit změnu balíčku do webů | rozhodnuto | `clown update` (jeden web) a `clown rollout` (všechny weby ze seznamu) v `clown-dev`, viz 3.11. | Je to hlavní cíl platformy. Wrapper už spouští úkoly v kontejneru webu, takže rollout je jen jejich posloupnost. Alternativa (Dependabot/Renovate PR do každého webu) dává smysl až s CI webů a produkčním nasazením. |

## 9. Co se musí ověřit při implementaci

- **Doctrine mapping z extension:** že se mapping z `MappingHelper::addAttribute()`
  volaného v `beforeCompile()` addonu skutečně uplatní (entita se načte,
  proxy a metadata se vygenerují). Pořadí extensions riziko není: nettrine
  vytváří mapping driver už ve fázi `loadConfiguration` a všechny
  `beforeCompile` běží až po ní (ověřeno v `Pass/ManagerPass.php`).
- **Runtime hook:** že `addSetup` na `application.application` v
  `beforeCompile()` addonu zavolá `register(Application)` před zpracováním
  požadavku.
- **Presentery addonů a zamčení:** že tag z core (3.3) poskládá fallbacky
  `PresenterFactory` pro presentery addonů a že obrácené pořadí pro modul
  `Admin` (3.4) funguje i pro odkazy (`{link}`, `{plink}`).
- **Discovery v `Bootstrap`:** že `Configurator::onCompile` stihne přidat
  extensions pod názvem z `extra.clown.name` včetně jejich konfiguračních
  sekcí v `site.neon`, a že extension `platform` zaregistrovaná jako první
  zabrání chybě o neznámé sekci (3.3).
- **Generovaný admin entry:** že příkaz `clown:assets:entry` vynechá vypnuté
  addony, že pořadí `composer install` → entry → `npm run build` funguje
  v Node kontejneru, že webpack umí importovat vstupy addonů přímo z
  `vendor/clown/*` a že sdílené závislosti (jQuery, TinyMCE) se nezdvojí (3.6).
- **Řazení migrací:** že vlastní `Comparator` seřadí migrace napříč složkami
  balíčků podle časové značky (3.7).
- **`@source` v presetu:** že relativní cesta na `vendor/clown/**` funguje i
  při symlinkované instalaci balíčku (3.6).

Ověřeno a už nepatří mezi body k ověření: hash `installed.json` předaný jako
statický parametr `Configurator` vyrábí nový kontejner i v produkčním režimu,
protože statické parametry jsou součástí cache klíče (3.3).

## 10. Záznam revize

První kontrola proti kódu opravila:

- Počet shodných souborů: 46 z 51, ne 45.
- `AffiliateUrlStartup::register()` není dnes v `www/index.php`; jde o plánovaný
  stav (addon `url-shortener` zatím nevyžaduje).
- Dashboard nepatří do platformy, ale do core (core má vlastní, web ho
  přebíjí). Stránka Log patří do core, stránka Balíčky do platformy.
- `PackageCatalogService` leží ve webu, ne v core.
- Role a oprávnění neexistují (původně otevřená otázka). Přidána kapitola 3.5
  a výchozí „vypnuto“ pro citlivé addony.
- Migrace core leží ve webu; core i addony potřebují vlastní (3.7).
- Admin bundle: místo „v platformě“ porovnány varianty s ohledem na Tailwind
  skenování šablon addonů (3.6).
- Invalidace cache: původní návrh „composer skript `post-autoload-dump`“ nestačí,
  protože composer nespouští skripty závislostí; navržen hash `installed.json`
  v cache klíči kontejneru (3.3).
- Semver přesunut na začátek postupu (původně předposlední krok).
- Přidán předpoklad, že stávající weby lze smazat a postavit znovu, a
  z toho plynoucí změny postupu (skeleton jako akceptační test).
- Produkční nasazení označeno jako mimo rozsah.

Druhá kontrola (připomínky kolegy, ověřeno v kódu) opravila:

- **Úvod** odporoval kapitole 0 (ve webu jen frontend).
- **Docker:** kritérium úspěchu tvrdilo aktualizaci přes balíček, kapitola 3.8
  přes `clown-dev`. Docker i wrapper `clown` jsou nově celé v `clown-dev`,
  platforma žádný `docker/` ani `bin/clown` neobsahuje (slepice a vejce).
- **Řazení migrací** bylo chybné: `AlphabeticalComparator` řadí podle celého
  názvu třídy včetně namespace. Opraveno vlastním `Comparator` (3.7).
- **Discovery nemůže být DI extension** (`DeprecatedException` při přidání
  extension během kompilace); běží v `Bootstrap` (3.3).
- **Presentery addonů** nikdo nenapojuje (fallbacky jen pro core, mapování jen
  v `App`). Původně označeno jako „k ověření“, ve skutečnosti potvrzená mezera
  řešená tagem v core.
- **Zjednodušení discovery:** doctrine mapping (`MappingHelper`) a runtime hook
  si registruje addon sám. Z `extra.clown` odpadly `entities` a `requires`.
- **Tailwind** může skenovat `vendor/clown/**`; problém „assets nezná sadu
  addonů“ tím z velké části mizí (3.6). Varianta A je přiznaná jako kompromis
  vůči zadání.
- **Skeleton** je výslovně „základní web“, platforma knihovna a kopie nesmí nést
  sdílený kód (3.10).
- **Cache v produkci:** doplněn požadavek mazat `temp/cache` při deployi
  (kapitola 2).
- Opravena formulace o migracích v kapitole 1 a upřesněno, že odpadnutí stubů
  se týká jen presenterů z core.

Třetí kontrola (další připomínky kolegy, ověřeno v kódu) opravila:

- **Web mohl přebít admin presenter**, ne jen šablonu: `PresenterFactory` zkouší
  nejdřív mapování webu (dnes to web dělá u `Admin:Homepage`). Doplněno
  zamčení presenterů, pořadí pro modul `Admin` se obrací (3.4).
- **JS addonů nikdo nenapojoval**: addony mají vlastní npm balíčky, na které
  composer balíček neodkazuje. Navrženo držet admin JS v composer balíčku
  addonu a zapojit ho generovaným entry z `installed.json` (3.6).
- **Cache v produkci:** hash `installed.json` v klíči funguje, protože statické
  parametry jsou součástí cache klíče. Bod z kapitoly 9 odškrtnut.
- **Pořadí u `MappingHelper`:** obava zbytečná, nettrine vytváří mapping
  driver ve fázi `loadConfiguration`. Bod v kapitole 9 zúžen.
- **Konvence časových značek migrací:** týká se jen počátečních migrací;
  upřesněno v 3.7.
- **Skeleton:** jeden composer balíček nemůže být knihovna i šablona projektu,
  proto samostatný `clown/web-skeleton`; je spustitelný a slouží jako
  integrační prostředí (3.10). Rozhodnutí přesunuto do kapitoly 8.
- **Doručení Dockeru** přesunuto mezi otevřené otázky (kapitola 8).
- **Databáze ve sdíleném stacku:** každý web vlastní DB a uživatel, řeší `init`
  (3.8).
- **Semver i pro npm balíčky** (krok 1), upraveno znění kapitoly 2 o admin
  bundlu a závěr „přijatého kompromisu“ v kapitole 0 pro Docker.

Čtvrtá kontrola (2026-12-14, další připomínky kolegy, ověřeno v kódu) opravila:

- **Generování admin entry** nemělo určeného vykonavatele: discovery běží v PHP
  při kompilaci, webpack v Node a entry musí existovat předem. Přidán
  konzolový příkaz `clown:assets:entry`, pořadí buildu a požadavek, že
  respektuje vypnuté addony (3.6, 3.8).
- **Tag pro presentery** platí pro libovolný modul, ne jen `Admin`
  (`clown-api` má presenter v modulu `Api`). Pro moduly mimo `Admin` má web
  přednost, pro `Admin` addon (3.3, 3.4).
- **Sekce `platform` v `site.neon`** potřebuje vlastní extension registrovanou
  jako první, jinak Nette spadne na neznámé sekci (3.3, kapitola 9).
- **Redakce:** úvodní poznámka o počtu revizí, osobní vyjádření v 3.3 a
  chybný název volby v kapitole 2 (kontejner má `autoRebuild`; `autoRefresh`
  patří jiným komponentám).

Pátá kontrola (2026-12-14, další připomínka kolegy, ověřeno v kódu) opravila:

- **Název extension** v `extra.clown`: discovery neznala název, pod kterým má
  addon zaregistrovat, a tedy ani název jeho sekce v `site.neon`. Přidán klíč
  `name` jako veřejný kontrakt addonu (3.3).
- **Redakce:** zalomení řádků v úvodní poznámce a v kapitole 2 a obecnější
  znění o volbě `autoRefresh` v této kapitole.

Rozhodnutí zadavatele po páté kontrole:

- **Autorizace:** do administrace budou chodit další lidé, proto je autorizace
  podmínkou před jejich zpřístupněním. Rozsah zatím dvě role (`admin`,
  `editor`), viz 3.5.
- **Základní web:** samostatný `clown/web-skeleton`, ne součást
  `clown/platform` (3.10, kapitola 8).
- **Plán:** postup implementace je rozepsaný v `PLATFORM_PLAN.md`. Pořadí
  v kapitole 7 je s ním srovnané (`clown-dev` první, autorizace před
  migracemi).

Srovnání se skutečným stavem (2026-12-14, ověřeno na disku):

- **Hlavní cíl** pojmenován výslovně: jedna změna v balíčku se rozšíří do
  všech webů. Přidána kapitola 3.11 (rollout přes `clown update` a
  `clown rollout`), kritérium úspěchu a řádek v kapitole 8. Zadavatel
  rollout potvrdil (rozhodnuto).
- **Rozhodnutí z kapitoly 8** potvrzená zadavatelem přepnuta na
  „rozhodnuto“ (Docker z checkoutu, rozsah platformy, admin JS v addonu,
  varianta A, odložený privátní zdroj).
- **Docker (3.8)** popisuje skutečnou podobu `clown-dev`: Traefik, nginx a
  php-fpm v jednom kontejneru, node jen na build, `init` zapisuje
  `config/local.neon`.
- **Path repozitáře** nemá natvrdo jen `clown-affiliate-shorturl`, ale 16
  addonů (kapitola 1, 3.9).
- **Pořadí:** zamčení adminu z fáze 3 se smí dostat do `main` až po verzích
  ve webech (kapitola 7, krok 3).
- Stav rozpracované práce po úkolech je v `PLATFORM_PLAN.md`.
