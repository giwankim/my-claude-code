---
name: spring-init
metadata:
  version: "0.6.0"
description: >-
  Initialize a new Spring Boot project using Spring Initializr via the spring CLI.
  Kotlin projects also get ktlint-gradle, kotlin-logging, springmockk (latest
  versions), and an .editorconfig by default.
  Use when the user says "new spring project", "spring init", "create spring boot app",
  "/spring-init", or wants to scaffold a new Spring Boot application. Also trigger when
  the user mentions Spring Boot setup, project scaffolding with Spring, or bootstrapping
  a new backend service with Spring, including adding a Boot module to an existing
  Gradle build. Not for changing the dependencies or config of an existing Boot app.
---

# Spring Init

Scaffold a Spring Boot project with the `spring` CLI: settle the settings, prove
them with a dry run, generate, then apply the user's house defaults.

`<skill-dir>` below is the directory containing this SKILL.md.

## 1. Prerequisites

`command -v spring python3`. If `spring` is missing, tell the user to run
`sdk install springboot` and stop.

Then read the live options:

```bash
python3 <skill-dir>/scripts/initializr.py options --language kotlin
```

It reports Boot versions by stability, project types, languages, and
`java_default`. Use its values rather than remembered ones: Boot versions leave
the service as they age (3.x is already gone), and dependency IDs get renamed.
Rerun it with the chosen `--language` if that is not Kotlin, because
`java_default` depends on it.

If the script cannot reach `start.spring.io`, stop and say so. Generation needs
the same service, so collecting answers first would waste the user's time.

## 2. Settle the settings

| Setting | Default |
|---------|---------|
| Build / language | Gradle-Kotlin / Kotlin |
| Boot | `boot_default` |
| Java | `java_default` |
| Group | `com.giwankim` |
| Artifact | current folder name |
| Packaging | JAR |
| Config format | YAML |
| Kotlin defaults | ktlint-gradle, kotlin-logging, springmockk, `.editorconfig` |
| Dependencies | none |

**Anything the user already said is settled.** Take it from the request, don't
ask it again, and don't re-ask to double check, because the confirmation in
section 3 shows every value. "Defaults for everything else" settles the rest of
the table. Ask only about what is still open, combining questions where the
host's tool allows:

1. **Use defaults or customize?** Show the defaults line. Skip if the request
   already implies either one.
2. **Customize only:** build tool + language, Boot version (stable first, then
   milestones and snapshots, labelled), Java, packaging, config format, and, for
   Kotlin, which Kotlin defaults to keep.
3. **Group and artifact**, unless the request names the artifact or accepts all
   defaults.
4. **Dependencies.** Get the compatible ones with
   `initializr.py deps --boot <version>`. Let the user browse by group or type
   IDs directly; add `--group "<name>"` for names and descriptions. The AI group
   has 50+ entries, so split it by purpose (LLM providers, vector databases,
   chat memory, ...). If the user describes a need ("postgres and kafka"), map it
   to IDs from this list.
5. **Layout**, when the build is Gradle and the working directory has a
   `settings.gradle(.kts)`: standalone project or subproject of that root? Skip
   if the request says which. Maven subprojects are not supported: the module's
   `<parent>` is already taken by `spring-boot-starter-parent`.

The artifact name becomes a path, so it must match
`^[A-Za-z0-9][A-Za-z0-9._-]*$`. Ask for another if it does not.

If `./<artifact>` already holds a project (a build file or `src/`), say what is
there and ask: delete and regenerate, use another name, or cancel. Accepting
defaults does not answer this one, since it destroys files.

### Asking questions (Claude Code and Codex)

Use the host's question tool: `AskUserQuestion` in Claude Code; in Codex,
`request_user_input_async`, or `request_user_input` where the current mode allows
it. Without one, ask in chat and end the turn. If a menu exceeds the tool's
option limit, put the full numbered list in the question text and accept free
text (numbers, ranges, IDs, or `key=value` pairs) rather than dropping choices.

Only a real answer counts. A tool that returns early, a preselected option, or
silence is not consent to delete or generate anything.

## 3. Dry run and confirm

```bash
python3 <skill-dir>/scripts/initializr.py check \
  --boot <boot> --java <java> --language <language> --deps <id,id>
python3 <skill-dir>/scripts/resolve_kotlin_extras.py <boot>   # Kotlin only
```

`check` asks the server what it would generate, without writing anything. Fix
problems here, before the user approves:

- **`error`**: unknown or incompatible dependency, unsupported Boot version, or
  a version that was never published. Tell the user and settle a new value.
- **`java` differs from `java_requested`**: Initializr silently lowers a Java
  version that the Boot or Kotlin release does not support, sometimes to a
  non-LTS one nobody chose. Offer the versions it will honor.
- **`boot`** is the normalized version (`4.1.0.RELEASE` becomes `4.1.0`). Use
  this value from here on.

If a Kotlin extra has no version, leave it out and say why. A guessed version
breaks dependency resolution.

Show one summary with every setting, the resolved Kotlin versions, the layout,
the target directory, and the exact command. Then ask: generate, change
something, or cancel. If the user already told you to go ahead without questions,
show the summary and continue. For Maven + Kotlin, note that ktlint-gradle is
skipped because it is a Gradle plugin.

## 4. Generate

```bash
spring init --type <type> --language <language> -b <boot> \
  -g <group> -a <artifact> -n <artifact> -j <java> -p <packaging> \
  -d <id,id> "<artifact>/"
```

- `--type` is `gradle-project-kotlin`, `gradle-project` (Groovy DSL), or
  `maven-project`.
- Leave out `-d` when there are no dependencies.
- Keep the trailing slash. Without it, a name containing a dot (`my.app`) is
  saved as a zip file instead of being extracted.
- `spring init` exits 0 even when the server refuses, so check that
  `./<artifact>/` holds a build file and read the output if it does not. If the
  dry run passed but this fails, suspect a stale CLI (`sdk install springboot`).

## 5. Finish the project

In this order, because ktlint needs both the `.editorconfig` and the module's own
Gradle wrapper:

1. **YAML config** (unless Properties was chosen): rewrite
   `src/main/resources/application.properties` as a nested `application.yaml`
   with the same settings, and delete the original. Do the same under
   `src/test/resources` if the file exists. Initializr always generates
   `.properties`, so skipping this leaves the user with the wrong format.
2. **Kotlin defaults** (Kotlin only): follow
   [references/kotlin-defaults.md](references/kotlin-defaults.md).
3. **Subproject only:** remove what the root build owns from `./<artifact>`:
   `gradlew`, `gradlew.bat`, `gradle/`, `settings.gradle(.kts)`, `HELP.md`,
   `.gitignore`, `.gitattributes`, and any `.gradle/`, `.kotlin/`, or `build/`
   left by the ktlint run. Add `include("<artifact>")` to the root settings file unless it is
   already there (`include '<artifact>'` in Groovy).

## 6. Verify and report

Check the files, not your memory of the steps:

- Boot and Java versions in the build file match the approved summary.
- `application.yaml` exists and `application.properties` does not (or the reverse
  for Properties).
- Kotlin: the checks at the end of `references/kotlin-defaults.md`.
- Subproject: the wrapper files are gone and the root settings include the module.

Report what was created, anything that differs from the summary, and how to run
it: `./gradlew bootRun`, `./mvnw spring-boot:run`, or, for a subproject,
`./gradlew :<artifact>:bootRun` from the root (suggest `gradle wrapper` if the root
has none). For Kotlin Gradle projects, mention that `./gradlew build` includes
`ktlintCheck` and `./gradlew ktlintFormat` fixes it.
