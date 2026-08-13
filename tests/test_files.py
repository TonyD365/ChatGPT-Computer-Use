import pytest

from app.security.permissions import PermissionError_


def test_write_and_read(ctx, allowed_dir):
    target = allowed_dir / "test.txt"
    ctx.files.write_file(str(target), "hello", "create")
    result = ctx.files.read_file(str(target))
    assert result["content"] == "hello"


def test_append(ctx, allowed_dir):
    target = allowed_dir / "a.txt"
    ctx.files.write_file(str(target), "1", "overwrite")
    ctx.files.write_file(str(target), "2", "append")
    assert ctx.files.read_file(str(target))["content"] == "12"


def test_create_existing_fails(ctx, allowed_dir):
    target = allowed_dir / "b.txt"
    ctx.files.write_file(str(target), "x", "create")
    with pytest.raises(PermissionError_) as exc:
        ctx.files.write_file(str(target), "y", "create")
    assert exc.value.code == "ALREADY_EXISTS"


def test_list(ctx, allowed_dir):
    (allowed_dir / "f1.txt").write_text("a")
    (allowed_dir / "sub").mkdir()
    result = ctx.files.list_dir(str(allowed_dir))
    names = {i["name"]: i["type"] for i in result["items"]}
    assert names["f1.txt"] == "file"
    assert names["sub"] == "dir"


def test_copy_move(ctx, allowed_dir):
    src = allowed_dir / "src.txt"
    ctx.files.write_file(str(src), "data", "create")
    dst = allowed_dir / "dst.txt"
    ctx.files.copy(str(src), str(dst))
    assert ctx.files.read_file(str(dst))["content"] == "data"
    moved = allowed_dir / "moved.txt"
    ctx.files.move(str(dst), str(moved))
    assert ctx.files.read_file(str(moved))["content"] == "data"


def test_mkdir_and_delete(ctx, allowed_dir):
    d = allowed_dir / "newdir"
    ctx.files.mkdir(str(d))
    assert d.is_dir()
    ctx.files.delete(str(d))
    assert not d.exists()


def test_delete_denied_by_default(ctx, allowed_dir):
    ctx.config.set("security.allow_file_delete", False)
    f = allowed_dir / "x.txt"
    ctx.files.write_file(str(f), "z", "create")
    with pytest.raises(PermissionError_) as exc:
        ctx.files.delete(str(f))
    assert exc.value.code == "OPERATION_NOT_ALLOWED"


def test_max_read_size(ctx, allowed_dir):
    ctx.config.set("security.max_read_bytes", 4)
    f = allowed_dir / "big.txt"
    ctx.files.write_file(str(f), "toolong", "create")
    with pytest.raises(PermissionError_) as exc:
        ctx.files.read_file(str(f))
    assert exc.value.code == "FILE_TOO_LARGE"


def test_traversal_write_rejected(ctx, allowed_dir):
    with pytest.raises(PermissionError_) as exc:
        ctx.files.write_file(str(allowed_dir / ".." / "escape.txt"), "x", "create")
    assert exc.value.code == "PATH_NOT_ALLOWED"
