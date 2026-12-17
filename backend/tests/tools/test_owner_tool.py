"""La herramienta del propietario de punta a punta, con la publicación y el secreto sustituidos por dobles."""
import shutil
import subprocess
from datetime import date
from pathlib import Path

import owner_tool
import pytest
import tufkit

from app.exceptions import AppError
from app.integrations.update import tuf_client

BUNDLE = "cuadra-linux-x64.tar.gz"


class FakePublisher(owner_tool.Publisher):
    """La rama de metadatos es una carpeta y el secreto un texto: lo que haría GitHub, sin GitHub."""

    def __init__(self, tmp_path):
        self.remote = tmp_path / "remote"
        self.remote.mkdir()
        self.secret = None
        self.deploy = None
        self.pushes = 0
        self.fail_push = False
        self._tmp = tmp_path

    def fetch(self):
        copy = self._tmp / f"fetch{self.pushes}-{len(list(self._tmp.iterdir()))}"
        shutil.copytree(self.remote, copy)
        return copy

    def publish(self, directory, message):
        if self.fail_push:
            raise owner_tool.ToolError("push failed")
        shutil.rmtree(self.remote)
        shutil.copytree(directory, self.remote, ignore=shutil.ignore_patterns(".git"))
        self.pushes += 1

    def set_secret(self, value):
        self.secret = value

    def replace_deploy_key(self, title, public_key, private_key):
        self.deploy = {"title": title, "public": public_key, "private": private_key}
        return "owner/repo"


class Session:
    """Una conversación con la herramienta: guarda lo que se imprime y contesta a lo que pregunta."""

    def __init__(self, tmp_path, answers=()):
        self.publisher = FakePublisher(tmp_path)
        self.repo_dir = tmp_path / "repo"
        self.repo_dir.mkdir()
        self.output = []
        self.prompts = []
        self.answers = list(answers)

    def pick(self, prompt):
        self.asked_language = getattr(self, "asked_language", 0) + 1
        return "en"

    def ask(self, prompt):
        self.prompts.append(prompt)
        return self.answers.pop(0) if self.answers else ""

    def run(self, *argv, answers=None):
        if answers is not None:
            self.answers = list(answers)
        return owner_tool.main(list(argv), publisher=self.publisher, ask=self.ask, pick=self.pick, out=self.output.append, repo_dir=self.repo_dir)

    @property
    def text(self):
        return "\n".join(self.output)

    def printed_keys(self):
        return [word for word in self.text.split() if word.startswith("cuadra-key-1:")]


def init(session, *extra):
    """Ejecuta init pegando de vuelta la clave que imprime, como haría el propietario desde su gestor."""

    def ask(prompt):
        session.prompts.append(prompt)
        return session.printed_keys()[-1]

    return owner_tool.main(["init", *extra], publisher=session.publisher, ask=ask, pick=session.pick, out=session.output.append, repo_dir=session.repo_dir)


def root_key_of(session):
    return tufkit.signer_from_text(session.printed_keys()[0])


def client_sees(session, served, tmp_path, state=None, bundle=BUNDLE):
    url = served(session.publisher.remote)
    first = (session.repo_dir / owner_tool.CHANNELS["prod"].root_file).read_bytes()
    return tuf_client.find_release(url, url + "/targets", state or tmp_path / "state", first, bundle)


def test_init_shows_the_root_key_once_stores_the_ci_key_and_publishes_a_root_the_app_trusts(tmp_path, served):
    session = Session(tmp_path)
    assert init(session) == 0
    assert len(session.printed_keys()) == 1                       # la clave raíz, una sola vez
    ci_text = session.publisher.secret
    assert ci_text.startswith("cuadra-key-1:") and ci_text not in session.text  # la del CI va al secreto y no se imprime
    assert (session.repo_dir / owner_tool.CHANNELS["prod"].root_file).exists()
    root = tufkit.signer_from_text(session.printed_keys()[0])
    assert tufkit.check_signs(root, tufkit.load(session.publisher.remote, "root").signed.roles["root"].keyids[0])
    # la clave del CI puede publicar un release y la app lo ve
    ci = tufkit.signer_from_text(ci_text)
    bundle = tmp_path / "bundle"
    bundle.write_bytes(b"x")
    tufkit.add_release(session.publisher.remote, ci, "2.2.0", {BUNDLE: bundle})
    assert client_sees(session, served, tmp_path).version == "2.2.0"


def test_init_does_not_continue_until_the_pasted_copy_signs(tmp_path):
    session = Session(tmp_path, answers=["cuadra-key-1:" + "A" * 43] * 3)
    assert session.run("init") == 1
    assert "error" in session.text and session.publisher.secret is None and session.publisher.pushes == 0
    assert not (session.repo_dir / owner_tool.CHANNELS["prod"].root_file).exists()


def test_init_never_overwrites_an_existing_root_without_start_over(tmp_path):
    session = Session(tmp_path)
    assert init(session) == 0
    session.output.clear()
    assert session.run("init") == 1 and "already exists" in session.text
    first_generation = tufkit.generation(tufkit.load(session.publisher.remote, "root"))
    assert init(session, "--start-over") == 0
    assert tufkit.generation(tufkit.load(session.publisher.remote, "root")) == first_generation + 1


def test_rotate_asks_for_the_root_key_prints_no_key_and_apps_follow(tmp_path, served):
    session = Session(tmp_path)
    init(session)
    root_text = session.printed_keys()[0]
    old_ci = session.publisher.secret
    state = tmp_path / "state"
    assert client_sees(session, served, tmp_path, state) is None
    session.output.clear()
    assert session.run("rotate", answers=[root_text]) == 0
    assert session.printed_keys() == [] and root_text not in session.text and session.publisher.secret not in session.text
    assert session.publisher.secret != old_ci
    assert tufkit.latest_version(session.publisher.remote, "root") == 2
    bundle = tmp_path / "bundle"
    bundle.write_bytes(b"x")
    tufkit.add_release(session.publisher.remote, tufkit.signer_from_text(session.publisher.secret), "2.2.0", {BUNDLE: bundle})
    assert client_sees(session, served, tmp_path, state).version == "2.2.0"


def test_rotate_with_the_wrong_key_changes_nothing(tmp_path):
    session = Session(tmp_path)
    init(session)
    secret, pushes = session.publisher.secret, session.publisher.pushes
    wrong = tufkit.signer_to_text(tufkit.new_signer())
    assert session.run("rotate", answers=[wrong, wrong, wrong]) == 1
    assert session.publisher.secret == secret and session.publisher.pushes == pushes
    assert session.run("rotate", answers=["garbage", "garbage", "garbage"]) == 1


def test_a_failed_publication_is_reported_and_the_old_root_stays_the_one_published(tmp_path):
    session = Session(tmp_path)
    init(session)
    session.publisher.fail_push = True
    assert session.run("rotate", answers=[session.printed_keys()[0]]) == 1
    assert tufkit.latest_version(session.publisher.remote, "root") == 1


def test_revoking_the_ci_key_makes_apps_refuse_what_the_old_key_signs(tmp_path, served):
    session = Session(tmp_path)
    init(session)
    leaked = tufkit.signer_from_text(session.publisher.secret)
    state = tmp_path / "state"
    assert client_sees(session, served, tmp_path, state) is None
    assert session.run("revoke-ci-key", answers=[session.printed_keys()[0]]) == 0
    assert "no longer works" in session.text
    bundle = tmp_path / "bundle"
    bundle.write_bytes(b"malicious")
    tufkit.add_release(session.publisher.remote, leaked, "9.9.9", {BUNDLE: bundle})
    with pytest.raises(AppError) as error:
        client_sees(session, served, tmp_path, state)
    assert error.value.code == "update_unverified"


def test_rotating_the_root_key_shows_the_new_one_once_and_apps_follow(tmp_path, served):
    session = Session(tmp_path)
    init(session)
    old_text = session.printed_keys()[0]
    state = tmp_path / "state"
    assert client_sees(session, served, tmp_path, state) is None
    answers = iter([old_text])

    def ask(prompt):
        session.prompts.append(prompt)
        return next(answers, None) or session.printed_keys()[-1]

    assert owner_tool.main(["rotate-root"], publisher=session.publisher, ask=ask, pick=session.pick, out=session.output.append, repo_dir=session.repo_dir) == 0
    keys = session.printed_keys()
    assert len(keys) == 2 and keys[1] != old_text and session.text.count(keys[1]) == 1 and session.text.count(old_text) == 1
    root = tufkit.load(session.publisher.remote, "root")
    assert set(root.signatures) == {tufkit.key_id(tufkit.signer_from_text(old_text)), tufkit.key_id(tufkit.signer_from_text(keys[1]))}
    bundle = tmp_path / "bundle"
    bundle.write_bytes(b"x")
    tufkit.add_release(session.publisher.remote, tufkit.signer_from_text(session.publisher.secret), "2.2.0", {BUNDLE: bundle})
    assert client_sees(session, served, tmp_path, state).version == "2.2.0"


def test_status_lists_the_expiries_and_prints_no_key(tmp_path):
    session = Session(tmp_path)
    init(session)
    session.output.clear()
    assert session.run("status") == 0
    assert "root" in session.text and "days left" in session.text and "cuadra-key-1:" not in session.text


def test_status_without_metadata_says_to_run_init(tmp_path):
    session = Session(tmp_path)
    assert session.run("status") == 1 and "init" in session.text


def test_short_expiries_can_be_chosen_for_the_test_channel(tmp_path):
    session = Session(tmp_path)
    assert init(session, "--days", "root=8", "--days", "timestamp=2", "--channel", "test") == 0
    status = tufkit.status(session.publisher.remote)
    assert round(status["root"]["days_left"]) == 8 and round(status["timestamp"]["days_left"]) == 2
    assert (session.repo_dir / owner_tool.CHANNELS["test"].root_file).exists()


@pytest.mark.parametrize("bad", ["root", "root=x", "nothing=3"])
def test_a_wrong_days_option_is_explained(tmp_path, bad):
    session = Session(tmp_path)
    assert session.run("status", "--days", bad) == 1 and "--days" in session.text


def test_the_two_channels_never_share_branch_secret_or_root_file():
    prod, test = owner_tool.CHANNELS["prod"], owner_tool.CHANNELS["test"]
    assert len({prod.branch, test.branch}) == len({prod.secret, test.secret}) == len({prod.root_file, test.root_file}) == 2


def test_the_github_publisher_replaces_the_branch_with_a_single_commit(tmp_path, monkeypatch):
    for name in ("GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME"):
        monkeypatch.setenv(name, "Test")
    for name in ("GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"):
        monkeypatch.setenv(name, "test@example.invalid")
    bare = tmp_path / "origin.git"
    subprocess.run(["git", "init", "--bare", "--quiet", "-b", "main", str(bare)], check=True)
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    subprocess.run(["git", "init", "--quiet", "-b", "main", str(checkout)], check=True)
    subprocess.run(["git", "remote", "add", "origin", str(bare)], cwd=checkout, check=True)
    publisher = owner_tool.GitHubPublisher(owner_tool.CHANNELS["test"], checkout)
    assert list(publisher.fetch().iterdir()) == []                  # la rama aún no existe
    for number in (1, 2):
        work = tmp_path / f"work{number}"
        work.mkdir()
        (work / f"{number}.root.json").write_text(str(number))
        publisher.publish(work, f"publish {number}")
    fetched = publisher.fetch()
    assert sorted(p.name for p in Path(fetched).iterdir() if p.name != ".git") == ["2.root.json"]
    count = subprocess.run(["git", "rev-list", "--count", "update-metadata-test"], cwd=bare, capture_output=True, text=True, check=True)
    assert count.stdout.strip() == "1"


def test_the_root_key_note_says_when_the_key_expires_and_how_to_renew_it(tmp_path, monkeypatch):
    monkeypatch.setattr(owner_tool, "dates_today", lambda: date(2026, 12, 17))
    session = Session(tmp_path)
    assert init(session, "--channel", "test", "--days", "root=8") == 0
    assert "EXPIRES: 2026-12-25" in session.text                       # hoy + 8 días, para guardar la fecha
    assert "owner_tool.py rotate --channel test" in session.text and "docs/key-rotation.md" in session.text


def test_deploy_key_registers_the_public_half_stores_the_private_one_and_prints_a_note_without_expiring_it(tmp_path, monkeypatch):
    monkeypatch.setattr(owner_tool, "dates_today", lambda: date(2026, 12, 17))
    session = Session(tmp_path)
    assert session.run("deploy-key") == 0
    registered = session.publisher.deploy
    assert registered["public"].startswith("ssh-ed25519 ") and registered["private"].startswith("-----BEGIN OPENSSH PRIVATE KEY-----")
    assert "[2026-12-17]" in registered["title"] and "owner_tool.py deploy-key" in registered["title"]  # la nota: de dónde rotarla
    assert "Rotate it by 2027-12-17" in session.text and "owner_tool.py deploy-key" in session.text
    assert session.text.count("-----BEGIN OPENSSH PRIVATE KEY-----\n") == 1        # la privada, una sola vez y dentro de la nota


def test_the_github_publisher_adds_the_new_deploy_key_before_removing_the_old_one(tmp_path, monkeypatch):
    calls = []

    def fake_run(*command, cwd=None, stdin=None):
        calls.append(command)
        if command[:2] == ("gh", "repo"):
            return "owner/repo\n"
        if command[:3] == ("gh", "api", "repos/owner/repo/keys"):
            return '[{"id": 7, "title": "Cuadra update metadata old"}, {"id": 9, "title": "someone else"}]'
        return ""

    monkeypatch.setattr(owner_tool, "_run", fake_run)
    publisher = owner_tool.GitHubPublisher.__new__(owner_tool.GitHubPublisher)
    publisher.repo_dir = tmp_path
    assert publisher.replace_deploy_key("Cuadra update metadata new", "ssh-ed25519 AAAA", "PRIVATE") == "owner/repo"
    verbs = [c[3] if c[2] == "-X" else "" for c in calls if c[1] == "api"]
    assert verbs == ["", "POST", "DELETE"]                                # lista, añade la nueva, borra solo la antigua nuestra
    assert any(c[:3] == ("gh", "secret", "set") and c[3] == owner_tool.DEPLOY_SECRET for c in calls)
    assert calls[-1][-1] == "repos/owner/repo/keys/7"


def test_input_reaches_the_command_with_its_line_ends_untouched():
    """On Windows the text mode of subprocess turned \\n into \\r\\n and the stored deploy key could not be read by ssh."""
    import sys
    out = owner_tool._run(sys.executable, "-c", "import sys; print(repr(sys.stdin.buffer.read()))", stdin="a\nb\n")
    assert out.strip() == "b'a\\nb\\n'"


def test_the_notes_come_in_the_language_chosen_with_the_option(tmp_path, monkeypatch):
    monkeypatch.setattr(owner_tool, "dates_today", lambda: date(2026, 12, 17))
    session = Session(tmp_path)
    assert session.run("deploy-key", "--lang", "es") == 0
    assert "Rótala antes del 2027-12-17" in session.text and "What: the SSH key" not in session.text
    assert not hasattr(session, "asked_language")                      # con la opción no pregunta


def test_the_language_is_asked_once_when_the_option_is_missing(tmp_path):
    session = Session(tmp_path)
    assert init(session) == 0
    assert session.asked_language == 1 and "What: the root signing key" in session.text
    assert owner_tool.root_key_note(owner_tool.CHANNELS["prod"], "cuadra-key-1:x", date(2026, 12, 17), 365, "es").count("CADUCA: 2027-12-17") == 1


def test_the_renew_command_in_the_note_keeps_the_chosen_language(tmp_path):
    session = Session(tmp_path)
    assert session.run("deploy-key", "--lang", "es") == 0
    assert "owner_tool.py deploy-key --lang es" in session.text
    assert "owner_tool.py rotate --channel prod --lang es" in owner_tool.root_key_note(owner_tool.CHANNELS["prod"], "k", date(2026, 12, 17), 365, "es")


def test_rotate_reminds_to_update_the_expiry_date_in_the_note(tmp_path):
    session = Session(tmp_path)
    init(session)
    root_text = session.printed_keys()[0]
    session.output.clear()
    assert session.run("rotate", answers=[root_text]) == 0
    assert "update the EXPIRES date in the note of the root key" in session.text


@pytest.mark.parametrize("lang", ["es", "en"])
def test_the_names_of_the_notes_do_not_depend_on_the_language(tmp_path, lang):
    session = Session(tmp_path)
    assert session.run("deploy-key", "--lang", lang) == 0
    assert "Title: CUADRA UPDATE DEPLOY KEY (SSH)" not in session.text and "CUADRA UPDATE DEPLOY KEY (SSH)\n" in session.text
    prod = owner_tool.root_key_note(owner_tool.CHANNELS["prod"], "k", date(2026, 12, 17), 365, lang)
    test = owner_tool.root_key_note(owner_tool.CHANNELS["test"], "k", date(2026, 12, 17), 365, lang)
    assert prod.startswith("CUADRA UPDATE ROOT KEY\n") and test.startswith("CUADRA UPDATE ROOT KEY (TEST)\n")


def test_the_root_key_note_says_which_channel_it_belongs_to(tmp_path):
    test = owner_tool.root_key_note(owner_tool.CHANNELS["test"], "k", date(2026, 12, 17), 8, "es")
    prod = owner_tool.root_key_note(owner_tool.CHANNELS["prod"], "k", date(2026, 12, 17), 365, "en")
    assert "Canal: PRUEBAS" in test and "NO es la clave de las versiones reales" in test
    assert "Channel: PRODUCTION" in prod and "TEST" not in prod
