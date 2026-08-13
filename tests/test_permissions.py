import os

import pytest

from app.security.permissions import PermissionError_, PermissionManager


def test_path_within_allowed(ctx, allowed_dir):
    target = allowed_dir / "file.txt"
    resolved = ctx.permissions.resolve_and_check(str(target))
    assert str(resolved).startswith(str(allowed_dir))


def test_traversal_rejected(ctx, allowed_dir):
    with pytest.raises(PermissionError_) as exc:
        ctx.permissions.resolve_and_check(str(allowed_dir / ".." / ".." / "etc" / "passwd"))
    assert exc.value.code == "PATH_NOT_ALLOWED"


def test_absolute_bypass_rejected(ctx):
    with pytest.raises(PermissionError_) as exc:
        ctx.permissions.resolve_and_check("/etc/passwd")
    assert exc.value.code == "PATH_NOT_ALLOWED"


def test_similar_prefix_rejected(ctx, allowed_dir, tmp_path):
    # A sibling directory whose name shares the allowed prefix must be rejected.
    sibling = tmp_path / "sandbox_evil"
    sibling.mkdir()
    with pytest.raises(PermissionError_) as exc:
        ctx.permissions.resolve_and_check(str(sibling / "x.txt"))
    assert exc.value.code == "PATH_NOT_ALLOWED"


@pytest.mark.skipif(os.name == "nt", reason="symlink test posix only")
def test_symlink_escape_rejected(ctx, allowed_dir, tmp_path):
    secret = tmp_path / "secret"
    secret.mkdir()
    (secret / "s.txt").write_text("top secret")
    link = allowed_dir / "escape"
    link.symlink_to(secret)
    with pytest.raises(PermissionError_) as exc:
        ctx.permissions.resolve_and_check(str(link / "s.txt"), must_exist=True)
    assert exc.value.code == "PATH_NOT_ALLOWED"


def test_nested_allowed_directory(ctx, allowed_dir):
    nested = allowed_dir / "a" / "b"
    nested.mkdir(parents=True)
    resolved = ctx.permissions.resolve_and_check(str(nested / "c.txt"))
    assert "a" in str(resolved) and "b" in str(resolved)


def test_no_allowed_directories(tmp_config):
    tmp_config.set("permissions.allowed_directories", [])
    pm = PermissionManager(tmp_config)
    with pytest.raises(PermissionError_) as exc:
        pm.resolve_and_check("/whatever")
    assert exc.value.code == "NO_ALLOWED_DIRECTORIES"


def test_operation_flag_denied(ctx):
    ctx.config.set("security.allow_file_delete", False)
    with pytest.raises(PermissionError_) as exc:
        ctx.permissions.check_operation("delete")
    assert exc.value.code == "OPERATION_NOT_ALLOWED"


def test_shell_always_off(ctx):
    ctx.config.set("security.allow_shell", True)
    assert ctx.permissions.allow_shell is False
