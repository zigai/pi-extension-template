# Pi Extension Template

A Sprout template for typed Pi coding agent extensions.

![Generating a Pi extension with Sprout](assets/demo.avif)

## Features

- Direct TypeScript entry with synchronous, I/O-free registration
- Optional prevalidated TypeBox settings only for extensions with real configuration
- Strict TypeScript, Oxlint, Oxfmt, Vitest, and Just recipes
- Source-level Pi loader tests and installed-package verification
- Optional GitHub Actions CI

## Requirements

- [Sprout](https://github.com/zigai/sprout)
- Git
- Node.js 26.13+ and npm 12.2.2+
- [GitHub CLI](https://cli.github.com/) (optional, for GitHub repository creation)

## Usage

Create a project directly:

```bash
sprout new zigai/pi-extension-template ./my-extension
```

Or:

```bash
uvx --from sprout-template sprout new zigai/pi-extension-template ./my-extension
```

Or add the template for reuse:

```bash
sprout add zigai/pi-extension-template --name pi
sprout new pi ./my-extension
```

Run `sprout new pi --help` to inspect template-specific flags:

```text
Usage: sprout new [options] TEMPLATE DESTINATION

Generate a project from a Sprout manifest.

Positional arguments:
  TEMPLATE                                     Trusted name, local path, or Git repository
                                               containing sprout.py
  DESTINATION                                  Target directory for the generated project

Options:
  --help                                       Show this help message and exit
  --force                                      Overwrite files in the destination directory if
                                               they already exist

Project:
  --package-name <name>                        Npm package name - Use the package name Pi
                                               should load from package.json.
  --repo-name <name>                           Repository name - Personal Pi extension repos
                                               usually start with pi-.
  --pi-version <version>                       Required Pi version - Generated packages
                                               require this Pi version. The default is the
                                               latest supported version or a newer local Pi
                                               installation.

Metadata:
  --author-name <name>                         Author name
  --author-email <email>                       Author email
  --description <text>                         Package description
  --repository-url <url>                       Repository URL

Git:
  --[no-]create-github-repo                    Create a GitHub repository now - Creates a
                                               GitHub repository via GitHub CLI and pushes the
                                               initial commit. [default: no]
  --github-repo-visibility <visibility>        GitHub repository visibility (choices: private,
                                               public) [default: private]
  --[no-]git-init                              Initialize a local Git repository and create an
                                               initial commit [default: yes]

Features:
  --[no-]include-settings                      Include user-editable extension settings -
                                               Choose this only when the extension has real
                                               configurable behavior; Pi can already disable
                                               packages. [default: no]
  --copyright-license <license>                Project license (choices: None, MIT,
                                               Apache-2.0, GPL-3.0, BSD-3-Clause, ...; 34
                                               available) [default: None]
  --github-actions <workflow>, --no-github-actions
                                               Select GitHub Actions workflows - Pick any
                                               workflows to include. Leave blank for none.
                                               (multiple values allowed) (choices: ci)
                                               [default: ci]
```

## Generated Project Structure

```text
your-project/
├── src/
│   ├── index.ts                   # extension entrypoint
│   ├── settings.ts                # optional TypeBox settings
│   └── settings-input.ts          # optional raw settings input
├── test/
│   └── load.test.ts               # source-level loader test
├── scripts/
│   └── package-check.mjs          # npm packaging verification
├── .github/workflows/             # optional CI workflows
├── .editorconfig
├── .gitignore
├── .oxfmtrc.json
├── AGENTS.md                      # agent lifecycle and development guide
├── Justfile
├── LICENSE                        # optional
├── oxlint.config.ts
├── package.json
├── README.md
└── tsconfig.json
```

## License

[MIT](LICENSE)
