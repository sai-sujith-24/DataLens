import pandas as pd
import pytest


@pytest.fixture
def sample_frame():
    return pd.DataFrame({
        "value": [1.0, 2.0, 3.0, 4.0, 100.0, None],
        "group": ["A", "A", "B", "B", "B", None],
        "maybe_number": ["1", "2", "3", "4", "5", None],
    })
