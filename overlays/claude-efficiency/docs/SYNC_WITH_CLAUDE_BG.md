# Синхронизация на Claude Code (VS Code) с AI Engineering Setups

Общият Git репозитори е [ai-engineering-setups](https://github.com/vpetukhov-wbss/ai-engineering-setups). ChatGPT и Claude синхронизират общите правила чрез версия на кода и PR-и. Използвай проверения branch/commit, който съдържа глобалния инсталатор.

## Еднократно на всяка машина

Отвори PowerShell в клонираното setup хранилище:

```powershell
py -3 scripts/install-global.py --harden
py -3 scripts/install-global.py --apply --harden
```

На macOS/Linux използвай `python3`. Пълното ръководство е в `docs/GLOBAL_CLAUDE_PROFILE.md` в upstream хранилището. Няма нужда от повторна глобална инсталация при всеки проект. Груповото добавяне на проектния overlay е по избор чрез `--projects-root`. Съхранявай специфичните проектни правила и знания в съответното хранилище. Реалните тестови команди и hooks се активират отделно, след проверка.

## Кратък промпт за Claude: еднократна синхронизация

```text
Use the reviewed AI Engineering Setups checkout as the source of shared
Claude Code engineering instructions. Run scripts/install-global.py in preview
mode, then apply the reviewed profile (--apply, --harden if approved).
Use --keep-models when existing provider/model settings must be preserved.
Report conflicts, effective model defaults and local backup path, without
printing secrets. Do not copy credential-bearing configuration or private
memory into repositories. Restart sessions and check /status, /effort and
/context in a fresh conversation.

For an existing application, use the global rules and skills by default.
If project-level efficiency files are required, use scripts/install.py
--efficiency-only --target <application> --apply; skip conflicting files.
Respect actual business rules, architecture and build/test scripts.
Activate optional quality receipts only with approved project checks.
Do not commit, push or deploy application changes unless requested.
```

## Нормална разработка

- Ползвай кратка целева сесия за всяка свързана задача. Зареждай нужните раздели и свързаните ограничения, проверявай ги в кода.
- Sonnet High е началната настройка; Opus/Fable, по-висок Effort и специализиран reviewer са достъпни при сложна задача. Ultracode е по избор.
- Изисквай реални тестове и доказателства. При неуспех изследвай причината.
- Използвай `/context-maintenance` при разраснала се памет или остарели инструкции. Пази историята и активната работа; не изключвай полезни интеграции.
- При следващо обновяване на общия setup повтори preview/apply с `--keep-models`, ако искаш да запазиш текущия си избор на модели.
