# Бърз старт (български)

**Име:** `ai-engineering-setups`

**Description:** Reusable Claude Code engineering setups, AI agents, skills and playbooks for .NET, C#, Blazor, MAUI, architecture, testing, security and DevOps.

## Claude Code и Codex във VS Code

Избери `dual` за общите инструкции и предаването за преглед. С `wbss` получаваш и десетте роли, без втора инсталация. Ако използваш технологичен профил като `angular`, първо инсталирай него. Отвори терминал в папката на този инструмент и посочи отделната папка на приложението.

```bash
project="/път/до/проекта"
python3 -B scripts/install.py --preset wbss --target "$project"
python3 -B scripts/install.py --preset wbss --target "$project" --apply
```

Ако видиш `APPEND`, прегледай предложените допълнения. Добави `--merge-instructions` към втората команда, ако ги приемаш. Провери реда `@AGENTS.md` в `CLAUDE.md` и опиши реалните команди за тестове в `AGENTS.md` извън маркирания блок. Настрой Codex за четене в средата, в която работи. Ролите следват правата на основната сесия.

1. В нови разговори използвай `/wbss status` в Claude Code и `$wbss status` в Codex. Сравни папката, правилата, тестовете и ограниченията. Провери коя версия се зарежда, ако имаш и лична команда със същото име.
2. В Claude Code задай `/wbss plan TASK-42` с цел и критерии. Запази резултата от `git rev-parse HEAD`, клона, разрешените пътища и списъка на заварените промени. Без наличен код и базова версия остани на етап планиране.
3. След одобрение възложи `/wbss build TASK-42` с точния обхват. Когато тестовете приключат, спри редакциите и задай `/handoff-check TASK-42 FULL-BASE-SHA`, като замениш примерните стойности.
4. Копирай върнатия ред `$handoff-review` и доказателствата в нов разговор с Codex в същата папка. За преглед с ролите на WBSS можеш да използваш `$wbss review` със същите аргументи. Повтори проверката за същия отпечатък преди приемане. При корекция изпълни отново засегнатите тестове и предай новата версия.

Не записвай отчет в работната папка по време на преглед. При Remote SSH и двата инструмента трябва да виждат същата работна папка на същата машина. Виж [ролите](../setups/wbss/README.md) и [ограниченията на проверката](../setups/dual/README.md#verification-boundary).

## Първо публикуване

1. В GitHub създай празно **Public** репозитори с горното име, без автоматично README/.gitignore/LICENSE.
2. Изтегли и разархивирай пакета. Влез в основната папка `ai-engineering-setups`.
3. Провери файловете и изпълни командите от [`GITHUB_REPOSITORY_METADATA.md`](../GITHUB_REPOSITORY_METADATA.md).
4. Провери дали GitHub Actions workflow `Validate AI setups` завършва успешно след първия push.

## Еднократна глобална инсталация (Windows)

Отвори PowerShell в `ai-engineering-setups` и изпълни:

```powershell
py -3 scripts/install-global.py --harden
py -3 scripts/install-global.py --apply --harden
```

На macOS/Linux използвай `python3` вместо `py -3`. Промените действат във всички Claude Code проекти с тази потребителска конфигурация. По подразбиране Sonnet High, Ultracode OFF, без забрана за Opus/Fable или по-висок Effort при сложни задачи. Общите правила и четирите skills са достъпни глобално. Паметта, специфичните бизнес правила, credentials и MCP интеграциите на проектите се запазват.

За групово добавяне на общия overlay към вече настроени хранилища използвай `--projects-root "D:\Code\DotNet"` (директни подпапки, можеш да повториш флага). Първо preview, после с `--apply`. Новите preset инсталации включват efficiency overlay автоматично. Съществуващите проектни файлове не се заменят. Виж [настройки, обновяване и rollback](GLOBAL_CLAUDE_PROFILE.md).

## Обновяване на 17-те .NET умения

Отвори PowerShell в актуалното копие на `ai-engineering-setups`. Първата команда показва промените. Втората ги прилага в разпознатите проекти в директните подпапки на посочената директория. Можеш да повториш `--projects-root` за още директории или да избереш един проект с `--project`.

```powershell
py -3 scripts/install-global.py --sync-dotnet --projects-root "D:\Code\DOTNET"
py -3 scripts/install-global.py --sync-dotnet --projects-root "D:\Code\DOTNET" --apply
```

Командата обновява уменията, свързаните справочници, шаблоните и двата помощни скрипта. Пази настройките, паметта и кода на приложението. При първо изпълнение разпознава оригиналните версии и добавя липсващи файлове. При следващо изпълнение запазва и файловете, премахнати след предишното обновяване. Използвай командата отново след нова версия на сетъпа.

- `SKIP` означава, че няма разпознат .NET профил. За нов проект използвай `scripts/install.py --preset dotnet --target <път>`.
- `CONFLICT` запазва местна промяна. `DEFER` оставя умението на досегашната му версия заради конфликт в зависимост. Другите умения могат да се обновят. Прегледай разликите преди commit.
- `Backup` посочва резервното копие за конкретната работна папка. Виж [как се възстановява](GLOBAL_CLAUDE_PROFILE.md#refresh-dotnet-skills).

В проекта провери с `py -3 scripts/validate-setup.py --skills-only`. След това започни нова сесия в Claude Code. Например напиши `/efcore-data Двама продавачи резервират последната бройка едновременно. Как ще докажеш, че само единият успява?` Оцени дали отговорът описва конкретни транзакции, проверява трайния резултат и различава нова заявка от повторение. Виж [51 задачи с критерии за оценка](../tests/dotnet-scenarios.md).

## Преди деплой на .NET приложение

Ако вече имаш настроени проекти, можеш да добавиш само проверката за деплой. В терминала на VS Code отвори папката `ai-engineering-setups` на машината, на която работи Claude Code. При Remote SSH това обикновено е отдалечената машина. Първата команда показва какво ще се добави. Втората го записва в личния профил.

```powershell
py -3 scripts/install-global.py --readiness-only
py -3 scripts/install-global.py --readiness-only --apply
```

На macOS и Linux замени `py -3` с `python3`. Моделите, правата и проектните файлове остават непроменени. При `CONFLICT` инсталаторът запазва твоя файл. Сравни го с новата версия. При нова инсталация на някой от четирите .NET профила проверката вече е включена.

Отвори приложението и започни нов чат в разширението Claude Code. Командите по-долу се пишат в чата. Примерът е за API за поръчки.

| Цел | Команда |
| --- | --- |
| Да видя рисковете без изпълнение на команди | `/production-readiness staging suggest Провери създаването на поръчка и фоновия процес за плащане.` |
| Да пусна разрешените локални проверки | `/production-readiness staging check Провери и повторно плащане след прекъснала връзка.` |
| Да поправя само конкретна констатация от последния отчет | `/production-readiness staging implement R10-1` |
| Да проверя готовността за production | `/production-readiness production check Сравни кандидата с образа от staging и провери плана за възстановяване.` |

Замени `R10-1` с реалния номер от отчета. За production посочи версията, идентификатора на образа, резултатите от CI и staging и данни за одобрението без пароли или ключове. Ако образът е различен, решението е **NO-GO**. При липсващи доказателства е **HOLD**. **GO** важи само за проверената среда. Самата проверка не стартира деплой и не спира външни команди в Jenkins или GitHub Actions.

Виж [подробното ръководство](../setups/dotnet/knowledge/PRODUCTION_READINESS.md), [отчета](../setups/dotnet/templates/RELEASE_CHECKLIST.md) и [връщането към предишна инсталация](GLOBAL_CLAUDE_PROFILE.md#update-and-rollback).

## Как се използва от всеки реален .NET проект

В основната папка на репозиторито със сетъпите:

```bash
# Преглед, без промени в проекта
python3 scripts/install.py --preset dotnet-maui --target /път/до/твоя/проект

# Копиране; съществуващите файлове НЕ се презаписват
python3 scripts/install.py --preset dotnet-maui --target /път/до/твоя/проект --apply
```

После отвори реалния проект в Claude Code. Полезни команди: `/maui-app-architecture`, `/maui-feature`, `/maui-blazor-hybrid`, `/maui-device-test`, `/maui-ios-release`, `/maui-android-release`, `/maui-desktop-release`.

**Важно:** допълни `CLAUDE.md` на реалния проект със специфичните му бизнес правила и контекст. Виж шаблона [`MAUI_CLAUDE_APPEND.md`](../overlays/maui-cross-platform/MAUI_CLAUDE_APPEND.md). Настройките от публичния репозитори не означават, че Claude може да публикува приложения в App Store или Google Play без нужните акаунти, подписване и одобрение.

## Платформи

- iOS/iPadOS: необходим е Mac с подходящ Xcode за build/signing.
- Android: Android SDK/JDK, емулатори и физически устройства; AAB за Google Play.
- Windows: WinUI 3, Windows build machine и MSIX или unpackaged deployment.
- macOS: Mac Catalyst, подписване и евентуална notarization.

**Проверка:** включеният скрипт валидира структурата на setup-а, но не компилира всички MAUI targets. Реалните проверки се извършват върху приложението и съответните build машини.

## Ionic Angular + Capacitor — iOS, Android и Web/PWA

```bash
python3 scripts/install.py --preset ionic-angular --target /path/to/ionic-project
python3 scripts/install.py --preset ionic-angular --target /path/to/ionic-project --apply

# Ако в същото репозитори има ASP.NET Core:
python3 scripts/install.py --preset dotnet-ionic-angular --target /path/to/fullstack-project --apply
```

Прочети `overlays/ionic-angular-capacitor/README.md` и добави указанията от `IONIC_CLAUDE_APPEND.md` в съществуващия CLAUDE.md. Това инсталира само инженерни правила, а не Ionic, Node, Xcode или Android SDK. Изграждането на Web bundle не доказва работеща native версия.
