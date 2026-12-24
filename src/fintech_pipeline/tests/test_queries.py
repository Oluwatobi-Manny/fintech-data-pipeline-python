from fintech_pipeline.queries import diff_balances


def test_identical_balances_give_no_differences():
    sql_balances = {
        ("w001", "NGN"): 74950,
        ("w002", "NGN"): 50000
    }
    python_balances = {
        ("w001", "NGN"): 74950,
        ("w002", "NGN"): 50000
    }
    result = diff_balances(sql_balances, python_balances)
    assert result == []

def test_different_balance_is_reported():
    sql_balances = {
        ("w001", "NGN"): 75000,
        ("w002", "NGN"): 50000
    }
    python_balances = {
        ("w001", "NGN"): 74950,
        ("w002", "NGN"): 50000
    }
    result = diff_balances(sql_balances, python_balances)
    assert result == [
        {
            "wallet_id":"w001",
            "asset": "NGN",
            "sql": 75000,
            "python": 74950
        }
    ]

def test_missing_key_on_sql_side_is_reported():
    sql_balances = {}
    python_balances = {
        ("w001", "NGN"): 74950
    }
    result = diff_balances(sql_balances, python_balances)
    assert result == [
        {
            "wallet_id":"w001",
            "asset": "NGN",
            "sql": None,
            "python": 74950
        }
    ]

def test_missing_key_on_python_side_is_reported():
    sql_balances = {
        ("w001", "NGN"): 74950
    }
    python_balances = {}
    result = diff_balances(sql_balances, python_balances)
    assert result == [
        {
            "wallet_id":"w001",
            "asset": "NGN",
            "sql": 74950,
            "python": None
        }
    ]