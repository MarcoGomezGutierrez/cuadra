# Keys: what they are, when to rotate them and how

You will read this in a year and will not remember anything. It is written for that. Everything runs on **your computer**
with one command; you never need to know how the protocol works.

Background and design: [self-update.md](self-update.md) (section "Trust model").

## The two keys in one minute

- **Root key.** The master key. It only says which CI key is valid. It lives in your password manager (secure note) and
  nowhere else. GitHub never has it. If you lose it, nothing breaks today (see "If you lose the root key").
- **CI key.** The key GitHub uses to sign every release and to renew the short expiries. It is a repository secret
  (`UPDATE_SIGNING_KEY`), so it is the one that could leak. You do not store it anywhere: the tool creates it and uploads it.

## When

| What | When | How |
|---|---|---|
| **Yearly ceremony** (renew the root and replace the CI key) | Once a year. A GitHub issue reminds you 60, 30, 14 and 7 days before the root expires. | `rotate` |
| **A CI key leaks** (or you suspect it) | Immediately. | `revoke-ci-key` |
| **Replace the root key itself** | Only if it may be exposed (password manager breach, lost device that held it) or every 2 or 3 years. | `rotate-root` |
| **Look at the state** | Any time. | `status` |

If a reminder issue arrives and you do nothing, the apps stop updating on the expiry date. They never install anything
unverified, and your data is untouched. The only fix is to run `rotate`.

## One-time setup (`init`)

Before the first release that carries the updater.

1. Install `uv` and `gh` if you do not have them, and sign in with `gh auth login`.
2. From the repository folder:
   ```
   uv run --with-requirements backend/requirements.txt python scripts/update/owner_tool.py init
   ```
3. The tool prints the **root key once**, as a single line starting with `cuadra-key-1:`. Copy that line into a **secure note** in your password manager (title it
   "Cuadra update root key"). Turn on two-step verification and emergency access in the password manager.
4. The tool asks you to paste the key back (hidden) and checks that it signs. It does not continue until it works, so you find
   out now, not in a year, if the copy is wrong.
5. It creates the CI key and uploads it as the secret `UPDATE_SIGNING_KEY` with `gh secret set`, without showing it, and
   publishes the first metadata on the `update-metadata` branch.
6. Commit the file it creates, `backend/app/constants/update_root.json` (it is public), in the branch where you are working.

Nothing private stays on your disk.

If `rotate` fails while pushing, the new CI key is already in the secret but not yet listed in the root. The CI tool refuses to
sign with a key the root does not list, so nothing wrong is published: run `rotate` again.

## The deploy key (`deploy-key`)

The repository rules let only the owner write to the `update-metadata*` branches. The workflows that publish and renew the
metadata do it with a **deploy key**: an SSH key registered in the repository with write access, whose private half is the
secret `UPDATE_DEPLOY_KEY`. It signs nothing: metadata that is not signed with the CI or root key is rejected by every app, so
a leaked deploy key can at most spoil the branch until the next renewal.

```
uv run --with-requirements backend/requirements.txt python scripts/update/owner_tool.py deploy-key
```

The command creates the key, registers the public half (its title says how to rotate it), stores the private half as the secret,
deletes the previous deploy key of this tool and prints a note for the password manager (the copy is optional). **Run the same
command once a year, or at once if the key may have leaked**: it replaces everything. It does not expire by itself; the note
gives the date to rotate it by.

## Notes for the password manager

`init` and `rotate-root` print the note of the root key between two lines, with the key, **the date it expires**, what it is
for and the command to renew it. `deploy-key` prints the one of the deploy key. The tool asks whether the notes should be in Spanish or English (`--lang es` or `--lang en` skips the question). Save the whole text of each note: in a year the
note is what tells you what the key is and how to rotate it.

## The test channel

Before the first real release the whole chain is tried with pre-releases (`v2.2.0-rc1`). A tag with a suffix builds bundles
that follow the **test channel**: its own root file (`update_root_test.json`), its own metadata branch
(`update-metadata-test`) and its own secret (`UPDATE_SIGNING_KEY_TEST`). It is fixed when the bundle is built (a `CHANNEL`
file), so users cannot end up on it and test keys never touch real releases.

```
uv run --with-requirements backend/requirements.txt python scripts/update/owner_tool.py init --channel test
```

The test channel has the same expiries as production (a year for the root) and the same warnings, so it behaves exactly
like the real one. The title of every warning issue says which channel it is about, `(TEST channel)` or `(PRODUCTION channel)`,
and the body says whether real users are affected. To see a warning quickly, create the test channel with short expiries
(`--days ROLE=N`, for example `--days root=8`). All the other commands take `--channel test` as well, for example `rotate --channel test`. When the test is over, delete the
pre-releases, their tags, the `update-metadata-test` branch and the `UPDATE_SIGNING_KEY_TEST` secret.

## Yearly ceremony (`rotate`)

```
uv run --with-requirements backend/requirements.txt python scripts/update/owner_tool.py rotate
```

1. The tool asks for the root key. Open the secure note, copy the key and paste it (nothing is shown on screen).
2. It creates a new CI key, uploads it as the secret `UPDATE_SIGNING_KEY`, signs a new `root.json` (new expiry, new CI key)
   and publishes it.
3. It prints the new expiry and what changed. Clear the clipboard (or let the password manager do it).

Apps pick up the new root the next time they check, with no update of the app. About two minutes.

## If a CI key leaks (`revoke-ci-key`)

Signs a new root without the leaked CI key and with a new one. Same command shape and same prompt for the root key:

```
uv run --with-requirements backend/requirements.txt python scripts/update/owner_tool.py revoke-ci-key
```

From the moment an app checks again, anything signed by the leaked key is refused. Also rotate whatever else was exposed
(for example, if the leak was a log, find out how and fix that first).

## Replacing the root key (`rotate-root`)

```
uv run --with-requirements backend/requirements.txt python scripts/update/owner_tool.py rotate-root
```

The tool asks for the **old** root key (to prove the change is yours) and creates a **new** one, which it prints once. Save
it in a new secure note, paste it back so the tool checks it, and delete the old note afterwards. It publishes a root signed by
both keys. Apps accept it because it is signed by the key they already trust.

## If you lose the root key

- Apps keep working and keep updating until the root expires (up to one year).
- You cannot sign a new root, so before it expires run `init` again: it creates a new root key, and every user reinstalls once
  with `get.ps1` or `get.sh`, which carry the new root. No data is lost.
- To avoid this: two-step verification, emergency access, and a separate encrypted export of the vault from time to time.

## What the tool never does

It never prints a key after `init`, never takes a key as an argument (arguments stay in the history), never writes one to a
file, and never sends one anywhere except the CI key to GitHub secrets. Anything asking you to do otherwise is wrong: stop.

## The reminder issues

A weekly workflow (`update-metadata.yml`) reads the published metadata. When the root expires in 60, 30, 14 or 7 days it opens
an issue that mentions you, once per threshold, with this guide linked. At 7 days the run also fails on purpose, so GitHub
sends a failed-run e-mail too. Turn on e-mail notifications for issues and for failed workflows in your GitHub settings.
If you get neither, check the "Actions" tab: GitHub disables scheduled workflows in a public repository with no activity
for 60 days, and the metadata expires then. Any push or release restarts them.
