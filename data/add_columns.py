import pandas as pd
import numpy as np

def add_coin_indicator():
    """Adds coin_indicator column to tweet_hourly_price_changes.csv
    0: Neither
    1: Just Bitcoin
    2: Just Dogecoin
    3: Both
    Note: AI helped me know how to write this code using a generic example, but I wrote it (Spencer)
    """
    # Load data
    df = pd.read_csv('./data/processed/tweet_hourly_price_changes.csv')

    # Create column
    df['coin_indicator'] = (
        df['tweet_text'].str.contains("bitcoin",
        case=False, na=False).astype(int)
        + 2 * df['tweet_text'].str.contains("dogecoin",
        case=False, na=False).astype(int)
    )

    # Write to csv
    df.to_csv('./data/processed/tweet_hourly_price_changes.csv')

if __name__ == '__main__':
    add_coin_indicator()