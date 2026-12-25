# Shared files: one contract in several repositories

**English** · [Українська](shared-files.uk.md)

> **This is a general process, not the rules of a particular project.**
> The organisation, repositories and tags in the examples are invented: replace them with your own.

An iOS app, an Android app, a web client and a backend live in different repositories, but they follow the same API contract, the same JSON schemas and the same test examples.
This guide compares the ways to share such files, says which one the handbook recommends and why, and shows the script that does it.

## In short

- The contract has one home: its own repository with released tags.
- Every application keeps **a copy of one released tag**, and CI proves that the copy is identical to that tag.
- This is called vendoring; it is an ordinary, widely used practice, provided that the copy names its version and a program checks it.
- A Git submodule solves the same task, but it moves the work to everybody who clones the project; see [the comparison](#2-the-options).
- No choice is forever: [section 4](#4-when-to-choose-another-way) names the signs that it is time to move to a package, a registry or a monorepo.

## Contents

1. [The task](#1-the-task)
2. [The options](#2-the-options)
3. [Why the handbook recommends a checked copy](#3-why-the-handbook-recommends-a-checked-copy)
4. [When to choose another way](#4-when-to-choose-another-way)
5. [Setting it up](#5-setting-it-up)
6. [Moving to a new version of the contract](#6-moving-to-a-new-version-of-the-contract)
7. [The check in CI](#7-the-check-in-ci)
8. [If something goes wrong](#8-if-something-goes-wrong)

## 1. The task

Whatever way you choose, it has to answer five questions:

| Question | Why it matters |
|---|---|
| Which version does this application follow? | Otherwise nobody can say why two clients behave differently |
| Can the project be built right after `git clone`? | A new person, CI and an AI agent start from there |
| What exactly changed? | The reviewer has to see the new field, not only a new number |
| Can somebody change the files unnoticed? | A contract corrected in one application is no longer a contract |
| Can each application move at its own pace? | An iOS release waits for App Review, and a backend release does not |

Copying files by hand once, without a version and a check, answers none of them.
That is the unprofessional way, and it is what people usually mean when they say that copying is bad.

## 2. The options

| Way | Good | Bad | When |
|---|---|---|---|
| **A copy of a tag with a check** (vendoring) | Builds right after `git clone` and without a network; the pull request shows every changed line; only the needed files; each application moves at its own pace | An update is started by a person or a bot; the same files are stored in several repositories; without the check people start editing the copy | Several repositories, and files of a modest size: contracts, schemas, fixtures |
| **Git submodule** | Built into Git; names an exact commit; no second copy in the history; hard to change unnoticed | See [the list below](#git-submodule-in-more-detail) | A closed team that already uses submodules, or a source too big to copy |
| **Git subtree** | Built into Git; the files are ordinary files after `git clone` | Copies a whole repository or a branch prepared for it; nothing says that the copy was edited here; long commands that are easy to get wrong | You change the shared code in the project and send the changes back |
| **Package**: SwiftPM, Maven, npm | A usual version number and a usual update command; can carry generated types, not only files | Several package systems for one contract; has to be published and, when it is private, needs access on every computer; a build may need the network | The contract is released often and clients want ready types |
| **Schema registry** | One place for all versions; can refuse an incompatible change before it is released | One more service to run or pay for; clients still need a way to get the files into the build | Many services and teams, event streams, Protobuf or Avro |
| **Monorepo** | The contract and all clients change in one commit; there are no versions to agree on | Needs build tools that understand what changed, and access rules inside one repository; moving there is a big project | One organisation, one release rhythm, and people who look after the build |
| **Download on every build** | Nothing to update | The build changes without a commit, fails without a network and cannot be repeated later | Never for a release build |

### Git submodule in more detail

A submodule is a link: the project stores the address of another repository and one commit id, and Git downloads the files separately.
It is exact, and for some teams it is the right choice.
Its cost is paid every day by everybody, not only by the person who updates the contract:

- After an ordinary `git clone` the folder is empty; it has to be `git clone --recurse-submodules`, or `git submodule update --init` afterwards.
- After switching a branch or `git pull` the folder may still hold the old commit, until `git submodule update` is run or `submodule.recurse` is turned on.
- CI needs an extra setting, for example `submodules: true` in `actions/checkout`, and a private source needs a token of its own.
- A pull request shows one changed commit id; the changed fields have to be looked up in the other repository.
- It always brings the whole repository, although the application may need two folders.
- A submodule may point to a commit that has no tag, or that was never pushed; then the clone fails for everybody else.
- The archive "Source code" that GitHub attaches to a release does not contain submodules.

### Who does it this way

- **Copies:** Go has a command for it, `go mod vendor`; Kubernetes keeps its dependencies in the folder `vendor`, and Chromium keeps other projects in `third_party` with their version written next to them.
- **Monorepo:** Google keeps most of its code in one repository, with build tools made for that.
- **Registries and packages:** Buf Schema Registry for Protobuf and Confluent Schema Registry for events.

Large companies do not all do the same: they choose by the number of teams and by the tools they can maintain.

## 3. Why the handbook recommends a checked copy

The recommendation is for the usual case: a few repositories on different platforms and one contract of text files.

1. **Everybody gets a working project.**
   `git clone` is enough for a person, for CI and for an AI agent without a network.
2. **The review is real.**
   The pull request "take contract v1.1.0" shows the new field and the changed test examples next to the code that uses them.
3. **It is the same on every platform.**
   Swift, Kotlin, TypeScript and C++ read ordinary files, so four package systems are not needed.
4. **A version is chosen on purpose.**
   Nothing changes until somebody changes the tag, so an iOS release does not depend on what happened in the contract yesterday.
5. **It is easy to leave.**
   The files stay in the same place when they start to arrive as a package or a submodule.

The weak side of a copy is that somebody edits it and the clients quietly diverge.
That is why the check is a required part and not an extra: **a copy without a check in CI is not recommended**.

The handbook delivers its own scripts to projects in the same way; [that choice](connect-a-project.md#7-why-copies-and-not-a-submodule-or-a-package) has a table of its own.

## 4. When to choose another way

| Sign | Look at |
|---|---|
| Every client writes the same types by hand and makes mistakes in them | A package with generated types, or a generator that runs on the copy |
| Many teams change the contract, and incompatible changes get into releases | A schema registry, or a compatibility check in the repository of the contract |
| Almost every task changes the contract and all clients at once | A monorepo |
| The shared files are large: video, models, design sources | A submodule, a package or file storage |
| People often have to change the shared code from inside the application | A subtree, or a package connected by a local path during development |
| Updates are forgotten and applications stay on old versions | The same copy, with a bot that opens a pull request for a new tag |

Write the decision and its sign into the decision log of the project, so that the next person knows when to come back to it.

## 5. Setting it up

The script [vendor.py](../../tools/vendor/vendor.py) is the module `vendor`.
Add it to `modules` in `handbook.toml` and run `update`, as [connecting a project](connect-a-project.md#6-updating) describes; it needs version 0.9.0 or newer.
If the project has an older version, run `update` first and add the module after that.

Then describe the source in the same `handbook.toml`:

```toml
[vendor-contract]
source = "https://github.com/example-org/shop-contracts"
tag = "v1.0.0"
copy = [
  "contract -> Specification/contract",
  "examples/orders.json -> Tests/Fixtures/orders.json",
]
```

| Key | What it means |
|---|---|
| `vendor-contract` | The name after `vendor-` is yours; a second source is one more section |
| `source` | An address Git can read; a path to a clone works too, but then CI has nothing to compare with |
| `tag` | A released tag; branches are refused, because a branch changes |
| `copy` | From where in the source to where in the project; a folder or one file |

Take the files:

```bash
scripts/handbook/hb vendor --update
```

The script reads the files from the tag, not from a working folder, so changes that were not released never get into the copy.
It also writes `vendor.lock.json` with the exact commit and the hash of every file.
Commit it together with the copy and do not edit it.

A folder on the right side of the arrow belongs to the copy: do not put your own files there.
Before the first update the script stops if other files already lie in these places, and it writes nothing.

## 6. Moving to a new version of the contract

1. In the repository of the contract the change is reviewed, merged and released with a new tag.
2. In the application change `tag` in `handbook.toml` and run `hb vendor --update`.
3. Look through `git diff`: it shows what the new version means for this application.
4. Change the code, run the tests and open an ordinary pull request.

Applications do not have to move on the same day.
While they are on different versions, the backend has to understand both, so [the contract](../analysis/requirements/api-contract.md) describes which changes are compatible.

**Need a field that the contract does not have?**
Change the contract first and the copy after it.
To try the change before its release, make a tag with a temporary name, such as `v1.1.0-try`, only in your clone of the contract, write it into `handbook.toml` and take it from there:

```bash
scripts/handbook/hb vendor --update --from contract=../shop-contracts
```

CI will not find such a tag in the source, so an unreleased contract cannot get into `main` by accident.
The same option takes a released tag when there is no network.

## 7. The check in CI

| Command | What it compares | Network |
|---|---|---|
| `hb vendor` | The copy with `vendor.lock.json` | Not needed; good for a local check before a pull request |
| `hb vendor --check` | The copy and the lock file with the tag in the source | Needed; made for CI |

```yaml
- name: The contract is the released one
  run: python3 scripts/handbook/vendor/vendor.py --check
```

The check fails when a file was changed, deleted or added by hand, when the lock file was corrected to hide it, when somebody moved the tag, and when the tag in `handbook.toml` was changed without an update.
A public source needs no token.
A private one needs read access for Git in CI: a separate key or token with the right to read only that repository.

Protect released tags in the repository of the contract with a ruleset: see [repository security](repository-security.md).

## 8. If something goes wrong

| Message | Cause and fix |
|---|---|
| `changed by hand …` | Somebody edited the copy: restore the file with `git restore`, and make the change in the contract |
| `not from source …` | Your own file lies in a folder of the copy: move it to another folder |
| `Nothing was written, because these files would be lost` | Other files lie where the copy should go: delete or move them, then repeat |
| `handbook.toml asks for …` | The tag was changed, but the files were not taken: run `--update` |
| `the tag … was moved` | A released tag now leads to another commit: ask the owner of the contract to release a new one |
| `cannot take the tag …` | There is no such tag, no network or no access: the line below the message says which |
| `… is a symbolic link or a submodule` | Only ordinary files are copied: choose a narrower folder in `copy` |
| `This project has no module "vendor"` | Add `vendor` to `modules` and run `hb update` |
