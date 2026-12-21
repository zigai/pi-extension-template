from __future__ import annotations

import re
import shutil
import subprocess
from collections.abc import Mapping, Sequence
from pathlib import Path
from urllib.parse import urlsplit

from jinja2 import Environment
from jinja2.ext import Extension

from sprout import (
    CurrentYearExtension,
    GitDefaultsExtension,
    LicenseExtension,
    ManifestContext,
    ProjectPostActionOptions,
    Question,
    author_questions,
    description_question,
    git_questions,
    github_context,
    kebab_case,
    license_question,
    package_license_value,
    parse_github_repository_url,
    render_project,
    repository_git_url,
    repository_url_question,
    repository_web_url,
    should_skip_license_file,
    skip_workflows,
    title_case,
    validate_npm_package_name,
    validate_repository_name,
    validate_semver,
    workflow_question,
)

# Helpers

workflow_choices = [("ci", "GitHub Actions CI")]
github_repo_topics = ("pi", "pi-extension", "pi-coding-agent")
extension_settings_package_version = "0.6.0"
minimum_pi_version = "0.84.0"

workflow_paths = {".github/workflows/ci.yml.jinja": "ci"}


def strip_pi_prefix(value: str) -> str:
    return value[3:] if value.startswith("pi-") and len(value) > 3 else value


def default_repo_name_for(destination: Path) -> str:
    repo = kebab_case(destination.name, fallback="pi-extension", digit_prefix="pi")
    return repo if repo.startswith("pi-") else f"pi-{repo}"


def semver_key(version: str) -> tuple[int, int, int]:
    major, minor, patch = version.split(".")
    return int(major), int(minor), int(patch)


def installed_pi_version() -> str:
    pi_executable = shutil.which("pi")
    if pi_executable is None:
        return minimum_pi_version

    try:
        result = subprocess.run(
            [pi_executable, "--version"],
            check=False,
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (OSError, subprocess.TimeoutExpired):
        return minimum_pi_version

    if result.returncode != 0:
        return minimum_pi_version

    version = result.stdout.strip().splitlines()[0] if result.stdout.strip() else ""
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        return minimum_pi_version

    return max(version, minimum_pi_version, key=semver_key)


def validate_minimum_pi_version(
    value: str, answers: Mapping[str, object] | None = None
) -> tuple[bool, str | None]:
    del answers
    match = re.match(r"^(\d+\.\d+\.\d+)(?:[-+]|$)", value.strip())
    if match is None:
        return True, None
    if semver_key(match.group(1)) < semver_key(minimum_pi_version):
        return False, f"Pi {minimum_pi_version} or later is required."
    return True, None


def package_name_without_scope(name: str) -> str:
    return name.rsplit("/", maxsplit=1)[-1]


def settings_loader_name(repo_name: str) -> str:
    feature_name = title_case(strip_pi_prefix(repo_name)).replace(" ", "")
    return f"load{feature_name or 'Extension'}Settings"


def normalized_repository_web_url(repository_url: str) -> str:
    cleaned = repository_url.strip().rstrip("/")
    if not cleaned:
        return ""

    web_url = repository_web_url(cleaned)
    if web_url:
        return web_url

    ssh_match = re.fullmatch(r"git@(?P<host>[^:]+):(?P<path>.+)", cleaned)
    if ssh_match is not None:
        path = ssh_match.group("path").lstrip("/").removesuffix(".git").rstrip("/")
        return f"https://{ssh_match.group('host')}/{path}" if path else ""

    parsed = urlsplit(cleaned)
    if parsed.scheme == "ssh" and parsed.hostname:
        path = parsed.path.lstrip("/").removesuffix(".git").rstrip("/")
        return f"https://{parsed.hostname}/{path}" if path else ""

    return cleaned.removesuffix(".git").rstrip("/")


def settings_schema_id(repository_url: str) -> str:
    web_url = normalized_repository_web_url(repository_url)
    repository = parse_github_repository_url(web_url)
    if repository is not None:
        return f"https://raw.githubusercontent.com/{repository.target}/HEAD/config.schema.json"
    return f"{web_url}/raw/HEAD/config.schema.json" if web_url else ""


def package_keywords(answers: Mapping[str, object]) -> list[str]:
    repo_name = str(answers["repo_name"])
    feature = strip_pi_prefix(repo_name)
    keywords = [*github_repo_topics, "pi-package"]
    if feature and feature not in keywords:
        keywords.append(feature)
    return sorted(keywords)


def package_dependencies(
    env: Environment, *, include_settings: bool
) -> list[tuple[str, str]]:
    if not include_settings:
        return []
    settings_package = str(
        env.globals.get("extension_settings_package_spec")
        or extension_settings_package_version
    )
    return [
        ("@zigai/pi-extension-settings", settings_package),
        ("typebox", "^1.4.7"),
    ]


def dev_dependencies(answers: Mapping[str, object]) -> list[tuple[str, str]]:
    pi_version = str(answers["pi_version"])
    dependencies = [
        ("@earendil-works/pi-coding-agent", f"^{pi_version}"),
        ("@types/node", "~22.19.21"),
        ("@vitest/coverage-v8", "^5.1.0"),
        ("oxfmt", "^0.79.0"),
        ("oxlint", "^1.94.0"),
        ("oxlint-rules", "0.4.4"),
        ("oxlint-tsgolint", "^7.0.2007"),
        ("typebox", "^1.4.7"),
        ("typescript", "^7.0.2"),
        ("vitest", "^5.1.0"),
    ]
    return sorted(dependencies, key=lambda item: item[0])


def peer_dependencies() -> list[tuple[str, str]]:
    return [("@earendil-works/pi-coding-agent", "*")]


def derived_answers(
    env: Environment, answers: Mapping[str, object]
) -> dict[str, object]:
    package_name = str(answers["package_name"])
    repo_name = str(answers["repo_name"])
    raw_repository_url = str(answers.get("repository_url") or "").strip()
    repo_context = github_context(raw_repository_url)
    web_url = normalized_repository_web_url(raw_repository_url)
    if web_url and not repo_context["repository_web_url"]:
        repo_context["repository_web_url"] = web_url
        repo_context["repository_url"] = web_url
        repo_context["repository_git_url"] = repository_git_url(web_url)

    result: dict[str, object] = dict(answers)
    result.setdefault("include_settings", False)
    result.setdefault("github_actions", [])
    result.setdefault("author_name", str(env.globals.get("git_user_name") or ""))
    result.update(repo_context)
    result.update(
        {
            "dev_dependencies": dev_dependencies(result),
            "keywords": package_keywords(answers),
            "license_value": package_license_value(
                str(answers.get("copyright_license") or "")
            ),
            "package_dependencies": package_dependencies(
                env, include_settings=bool(result["include_settings"])
            ),
            "package_name_unscoped": package_name_without_scope(package_name),
            "peer_dependencies": peer_dependencies(),
            "settings_loader_name": settings_loader_name(repo_name),
            "settings_schema_id": settings_schema_id(raw_repository_url),
            "title_name": title_case(repo_name),
        }
    )
    return result


# Sprout manifest

template_dir = "template"

extensions: Sequence[type[Extension]] = (
    GitDefaultsExtension,
    CurrentYearExtension,
    LicenseExtension,
)


def title(context: ManifestContext) -> str:
    return f"Generating a Pi extension package in {context.destination}"


def should_skip_file(relative_path: str, answers: Mapping[str, object]) -> bool:
    if should_skip_license_file(relative_path, answers):
        return True
    if not bool(answers.get("include_settings")) and relative_path in {
        "src/settings-input.ts.jinja",
        "src/settings.ts.jinja",
    }:
        return True
    return skip_workflows(relative_path, answers, workflow_paths)


def questions(env: Environment, destination: Path) -> list[Question]:
    suggested_repo = default_repo_name_for(destination)

    def default_repo_name(answers: Mapping[str, object]) -> str:
        package_name = str(answers.get("package_name") or suggested_repo)
        return kebab_case(
            package_name_without_scope(package_name),
            fallback=suggested_repo,
            digit_prefix="pi",
        )

    return [
        Question(
            key="package_name",
            prompt="npm package name",
            help="Use the package name Pi should load from package.json.",
            default=suggested_repo,
            validators=[validate_npm_package_name],
        ),
        Question(
            key="repo_name",
            prompt="Repository name",
            help="Personal Pi extension repos usually start with pi-.",
            default=default_repo_name,
            validators=[validate_repository_name],
        ),
        *author_questions(env, allow_empty=True),
        description_question(prompt="Package description"),
        Question.yes_no(
            key="include_settings",
            prompt="Include user-editable extension settings?",
            help_text="Choose this only when the extension has real configurable behavior; Pi can already disable packages.",
            default=False,
        ),
        repository_url_question(
            env,
            repo_name_key="repo_name",
            fallback_repo_name="pi-extension",
            default_repo_name=default_repo_name,
        ),
        Question(
            key="pi_version",
            prompt="Required Pi version",
            help="Generated packages require this Pi version. The default is the latest supported version or a newer local Pi installation.",
            default=lambda _answers: installed_pi_version(),
            validators=[validate_semver, validate_minimum_pi_version],
        ),
        license_question(),
        workflow_question(workflow_choices, default=["ci"]),
        *git_questions(),
    ]


def apply(context: ManifestContext) -> list[Path]:
    return render_project(
        context,
        answers=derived_answers(context.env, context.answers),
        skip=should_skip_file,
        post_actions=ProjectPostActionOptions(
            commit_message="chore: initialize pi extension",
            fallback_repo_name="pi-extension",
            topics=github_repo_topics,
        ),
    )
