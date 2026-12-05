from app.core.security import hash_password, hashes_match, keyed_hash, random_otp, verify_password


def test_password_hash_is_salted_and_verifiable() -> None:
    first = hash_password("correct horse battery staple")
    second = hash_password("correct horse battery staple")

    assert first != second
    assert verify_password(first, "correct horse battery staple")
    assert not verify_password(first, "wrong password")


def test_keyed_hash_comparison_rejects_changed_value() -> None:
    stored = keyed_hash("123456", "test-secret")

    assert hashes_match(stored, "123456", "test-secret")
    assert not hashes_match(stored, "123457", "test-secret")


def test_otp_is_six_digits() -> None:
    otp = random_otp()

    assert len(otp) == 6
    assert otp.isdigit()
