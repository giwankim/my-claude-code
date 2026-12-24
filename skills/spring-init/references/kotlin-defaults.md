# Kotlin Defaults

The user's additions to every Kotlin project. Java and Groovy projects get none
of this.

| Default | Coordinate | Gradle | Maven |
|---------|------------|--------|-------|
| ktlint-gradle | plugin `org.jlleitschuh.gradle.ktlint` | yes | no |
| kotlin-logging | `io.github.oshai:kotlin-logging-jvm` (implementation) | yes | yes |
| springmockk | `com.ninja-squad:springmockk` (test) | yes | yes |
| `.editorconfig` | copy of `assets/editorconfig` | yes | yes |

Boot's BOM manages none of these, so each needs an explicit version. Leave the
generated dependencies, Mockito included, as they are.

## Versions

Use exactly what `scripts/resolve_kotlin_extras.py <boot>` printed for the
confirmation summary. It picks the newest stable releases and the springmockk
line that fits the Boot generation (5.x for Boot 4). Show the user any `note`.
For an entry with `"version": null`, leave that default out.

## 1. `.editorconfig`

Copy `assets/editorconfig` with `cp`, unchanged. It is the user's chosen style,
and values such as `INTELLIJ_IDEA` are valid as written. It has to be in place
before ktlint runs: it switches ktlint away from its `ktlint_official` style, and
formatting under the wrong style makes changes that a second run does not undo.

- **Standalone:** `./<artifact>/.editorconfig`.
- **Subproject:** the Gradle root, so it covers every module. If the root already
  has one, leave it alone and tell the user it governs the new module. Don't put
  one in the module: `root = true` would cut it off from the root's settings.

## 2. Build file

Put the plugin last in `plugins { }`, kotlin-logging after the last
`implementation`, and springmockk after the last `testImplementation`, using the
file's indentation.

`build.gradle.kts`:

```kotlin
id("org.jlleitschuh.gradle.ktlint") version "<ktlint>"
implementation("io.github.oshai:kotlin-logging-jvm:<kotlin-logging>")
testImplementation("com.ninja-squad:springmockk:<springmockk>")
```

With ktlint enabled, also append this block. Spring's dependency management
applies to every configuration, so it moves ktlint's embedded Kotlin compiler to
the project's Kotlin version, and ktlint then fails to parse every file. The block
gives ktlint back the version it asks for, without naming one that would go stale:

```kotlin
// Keep Spring's dependency management from changing the Kotlin version ktlint was built with.
configurations.matching { it.name.startsWith("ktlint") }.configureEach {
	resolutionStrategy.eachDependency {
		if (requested.group == "org.jetbrains.kotlin") requested.version?.let { useVersion(it) }
	}
}
```

`build.gradle` takes the same lines in Groovy syntax
(`id '...' version '...'`, `implementation '...'`), and this form of the block:

```groovy
// Keep Spring's dependency management from changing the Kotlin version ktlint was built with.
configurations.matching { it.name.startsWith('ktlint') }.configureEach {
	resolutionStrategy.eachDependency { details ->
		if (details.requested.group == 'org.jetbrains.kotlin' && details.requested.version) {
			details.useVersion(details.requested.version)
		}
	}
}
```

`pom.xml`: add both as `<dependency>` entries with a `<version>`, springmockk with
`<scope>test</scope>`, in the project's own `<dependencies>`. The
`kotlin-maven-plugin` configuration has a nested `<dependencies>` too; that is the
wrong one.

## 3. ktlint (Gradle only)

Initializr writes tabs, which fail `ktlintCheck`, and the plugin adds that check
to `./gradlew build`. Without this step the user's first build fails on code they
never wrote. From inside `./<artifact>`:

```bash
./gradlew ktlintFormat --console=plain -q
./gradlew ktlintCheck --console=plain -q
```

Use two separate commands, so the check sees the formatted files. Judge by exit
code; `sun.misc.Unsafe` warnings are noise. ktlint compiles nothing, so the
project's Java toolchain does not have to be installed.

Leave the Gradle daemon running. `./gradlew --stop` would also stop daemons serving
the user's other builds.

If either fails, keep the project and the other defaults, show the output, and
tell the user to run `./gradlew ktlintFormat` before their first build.

**Subproject whose root already declares the ktlint plugin** (in the root build
file or `gradle/libs.versions.toml`): add it to the module without a version,
because Gradle rejects a versioned request for a plugin already on the classpath.
The module can't resolve it standalone, so run
`./gradlew :<artifact>:ktlintFormat` from the root after registering the module.

## Checks

- Each enabled coordinate is in the build file at the approved version.
- `cmp` finds no difference between the `.editorconfig` and the asset, unless the
  root already had its own.
- `ktlintCheck` exited 0, or the user was told what to run.
