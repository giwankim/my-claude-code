#!/usr/bin/env python3
"""Query start.spring.io for what spring-init needs, in compact form.

Usage:
  initializr.py options [--language kotlin]
      Boot versions, project types, languages, packagings, Java versions, and
      `java_default`: the newest Java the server really generates for the latest
      stable Boot release and the given language.
  initializr.py deps --boot VERSION [--group NAME]
      Dependencies compatible with VERSION. Without --group: IDs by group.
      With --group: ID, name and description for that group.
  initializr.py check --boot VERSION --java N [--language kotlin] [--deps a,b]
      Dry run against the server, writing nothing. Reports the Boot and Java
      versions that would actually be generated, or the server's error.

Prints JSON. Exits 1 on failure, with an `error` field saying why.
"""

import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

SERVICE = "https://start.spring.io"
# The older representations report ids such as 4.1.0.RELEASE, which were never
# published to Maven Central and make generation fail.
METADATA_TYPE = "application/vnd.initializr.v2.2+json"
QUALIFIER_RANK = {"M": 0, "RC": 1, "SNAPSHOT": 2, "": 3}


class InitializrError(Exception):
    pass


def fetch(path="/", params=None, accept="*/*"):
    url = SERVICE + path + ("?" + urllib.parse.urlencode(params) if params else "")
    request = urllib.request.Request(url, headers={"Accept": accept, "User-Agent": "spring-init-skill"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", "replace")
        try:
            body = json.loads(body).get("message") or body
        except ValueError:
            pass
        raise InitializrError(f"HTTP {error.code}: {body}") from error
    except OSError as error:
        raise InitializrError(f"cannot reach {SERVICE}: {error}") from error


def normalize(version):
    """Turn legacy ids into published ones: 4.1.0.RELEASE -> 4.1.0."""
    version = re.sub(r"\.RELEASE$", "", version.strip())
    version = re.sub(r"\.BUILD-SNAPSHOT$", "-SNAPSHOT", version)
    return re.sub(r"\.(M|RC)(\d+)$", r"-\1\2", version)


def version_key(version):
    match = re.match(r"^(\d+(?:\.\d+)*)(?:-(M|RC|SNAPSHOT)(\d*))?$", normalize(version))
    if not match:
        raise InitializrError(f"not a Spring Boot version: {version}")
    numbers = [int(part) for part in match.group(1).split(".")]
    numbers += [0] * (3 - len(numbers))
    return tuple(numbers), QUALIFIER_RANK[match.group(2) or ""], int(match.group(3) or 0)


def in_range(version, version_range):
    if not version_range:
        return True
    key = version_key(version)
    match = re.match(r"^([\[(])([^,]+),([^\])]+)([\])])$", version_range)
    if not match:
        return key >= version_key(version_range)
    opening, low, high, closing = match.groups()
    low, high = version_key(low), version_key(high)
    return (key >= low if opening == "[" else key > low) and (key <= high if closing == "]" else key < high)


def check(boot, java, language, deps=""):
    boot = normalize(boot)
    params = {
        "type": "maven-project",  # /pom.xml previews any project, whatever its build tool
        "language": language,
        "bootVersion": boot,
        "javaVersion": java,
        "dependencies": deps,
    }
    pom = fetch("/pom.xml", params)
    actual_boot = re.search(r"<artifactId>spring-boot-starter-parent</artifactId>\s*<version>([^<]+)<", pom)
    actual_java = re.search(r"<java\.version>([^<]+)<", pom)
    if not (actual_boot and actual_java):
        raise InitializrError("preview has no Boot or Java version; the pom.xml format may have changed")
    return {"boot": actual_boot.group(1), "java": actual_java.group(1), "java_requested": java}


def options(metadata, language):
    boot = {"stable": [], "milestone": [], "snapshot": []}
    for value in metadata["bootVersion"]["values"]:
        version = normalize(value["id"])
        rank = version_key(version)[1]
        kind = "stable" if rank == 3 else "snapshot" if rank == 2 else "milestone"
        boot[kind].append(version)
    for versions in boot.values():
        versions.sort(key=version_key, reverse=True)

    javas = sorted((v["id"] for v in metadata["javaVersion"]["values"]), key=int, reverse=True)
    result = {
        "boot": boot,
        "boot_default": boot["stable"][0] if boot["stable"] else None,
        "java": javas,
        "java_default": None,
        "types": [v["id"] for v in metadata["type"]["values"] if v["tags"].get("format") == "project"],
        "languages": [v["id"] for v in metadata["language"]["values"]],
        "packaging": [v["id"] for v in metadata["packaging"]["values"]],
    }
    if result["boot_default"]:
        for java in javas:
            if check(result["boot_default"], java, language)["java"] == java:
                result["java_default"] = java
                break
    return result


def dependencies(metadata, boot, group_name):
    groups = {}
    for group in metadata["dependencies"]["values"]:
        compatible = [d for d in group["values"] if in_range(boot, d.get("versionRange"))]
        if compatible:
            groups[group["name"]] = compatible
    if group_name is None:
        return {name: [d["id"] for d in deps] for name, deps in groups.items()}
    for name, deps in groups.items():
        if name.lower() == group_name.lower():
            return {name: [{k: d.get(k, "") for k in ("id", "name", "description")} for d in deps]}
    raise InitializrError(f"no group {group_name!r} for Boot {boot}; groups: {', '.join(groups)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    sub = commands.add_parser("options")
    sub.add_argument("--language", default="kotlin")
    sub = commands.add_parser("deps")
    sub.add_argument("--boot", required=True)
    sub.add_argument("--group")
    sub = commands.add_parser("check")
    sub.add_argument("--boot", required=True)
    sub.add_argument("--java", required=True)
    sub.add_argument("--language", default="kotlin")
    sub.add_argument("--deps", default="")
    args = parser.parse_args()

    try:
        if args.command == "check":
            result = check(args.boot, args.java, args.language, args.deps)
        else:
            metadata = json.loads(fetch(accept=METADATA_TYPE))
            if args.command == "options":
                result = options(metadata, args.language)
            else:
                result = dependencies(metadata, args.boot, args.group)
    except InitializrError as error:
        print(json.dumps({"error": str(error)}, indent=2))
        return 1
    # One line per top-level key keeps the full dependency list short.
    lines = [f"  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}" for k, v in result.items()]
    print("{\n" + ",\n".join(lines) + "\n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
