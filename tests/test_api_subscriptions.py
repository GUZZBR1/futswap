"""Renovação, cancelamento, crédito só de foto e upload fechado."""

from api.store import PREVIEWS_PER_CREDIT, Store


def _wallet(tmp_path, **grant):
    store = Store(tmp_path)
    store.init()
    store.grant_wallet("w", "sub_12345678", **grant)
    return store


def test_renewal_resets_balance_once_per_invoice(tmp_path):
    store = _wallet(tmp_path, credits=5)
    with store.tx() as db:
        db.execute("UPDATE wallets SET credits = 1")
    assert store.renew_wallet("sub_12345678", "in_00000001", 5)
    with store.tx() as db:
        db.execute("UPDATE wallets SET credits = 2")
    assert store.renew_wallet("sub_12345678", "in_00000001", 5)  # reenvio do webhook
    assert store.get_wallet("w")["credits"] == 2
    assert store.renew_wallet("sub_12345678", "in_00000002", 5)
    assert store.get_wallet("w")["credits"] == 5
    assert store.get_wallet("w")["previews_left"] == 5 * PREVIEWS_PER_CREDIT
    assert not store.renew_wallet("sub_desconhecida", "in_00000003", 5)


def test_revoke_removes_credits_and_library(tmp_path):
    store = _wallet(tmp_path, credits=5)
    store.revoke_wallet("w", "sub_12345678")
    wallet = store.get_wallet("w")
    assert (wallet["credits"], wallet["previews_left"], wallet["clips"]) == (0, 0, [])
    assert store.renew_wallet("sub_12345678", "in_atrasada", 5)
    assert store.get_wallet("w")["credits"] == 0


def test_photo_credit_does_not_buy_video(tmp_path):
    from api.store import _charge, _refund

    store = _wallet(tmp_path, credits=0, photo_credits=1)
    with store.tx() as db:
        assert _charge(db, "w", "preview", photo=False) == ("no_credits", 0)
        assert _charge(db, "w", "final", photo=False) == ("no_credits", 0)
        assert _charge(db, "w", "final", photo=True) == (None, 2)
    assert store.get_wallet("w")["photo_credits"] == 0


def test_refund_before_grant_leaves_wallet_empty(tmp_path):
    store = Store(tmp_path)
    store.init()
    store.revoke_wallet("w", "cs_12345678")
    store.revoke_wallet("w", "cs_12345678")  # aviso repetido
    store.grant_wallet("w", "cs_12345678", credits=1)
    assert store.get_wallet("w")["credits"] == 0
