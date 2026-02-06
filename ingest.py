
import zipfile

from numpy import append
import httpx
import asyncio
import os
import zipfile
from datetime import datetime, timedelta
import pandas as pd
import glob

async def main():
    await download_data_range(
        start_date=datetime(2017, 8, 1), 
        data_type='trades',
        symbol= "BTCUSDT",
    )

async def download_trade_data(symbol, year, month, day, market="spot", data_type="trades"):

    base_url = f"https://data.binance.vision/data/{market}/monthly/{data_type}/{symbol}"
    filename = f"{symbol}-{data_type}-{year}-{month:02d}.zip"

    url = f"{base_url}/{filename}"

    print("downloading")

    async with httpx.AsyncClient() as client:
        try:
            res = await client.get(url)

            if res.status_code == 200:
                with open(filename, 'wb') as f:
                    async for chunk in res.aiter_bytes():
                        f.write(chunk)


                await combine_csvs_to_parquet(filename)

                os.remove(filename)
                return True

            else:
                print(f"Error downlaoding {year} -- {month:02d} (Status: {res.status_code})")
                return False


        except Exception as e:
            print(f"x Error {year}-- {month:02d}: {e}")
            return False


async def download_data_range(start_date, symbol: str, end_date=None, data_type='trades', market='spot'):

    if end_date is None:
        end_date = datetime.now()

    os.makedirs("data", exist_ok=True)

    current = start_date.replace(day= 1)

    downloaded = 0
    failed = 0

    while current <= end_date:
        success = await download_trade_data(symbol, current.year, current.month, current.day, market, data_type)

        if success:
            downloaded += 1

        else:
            failed += 1

        #then we move to the next month
        current = (current + timedelta(days=32)).replace(day=1)




async def combine_csvs_to_parquet(filename, pattern= 'data/BTCUSDT-trades-*.csv', output='btcusdt_all_trades.parquet'):
    #get the directory and number of csv files
    #loop over them 
    #conver the time to datetime
    #write to parquet

    with zipfile.ZipFile(filename, "r") as zip_ref:
        zip_ref.extractall("data/")

    csv_files = sorted(glob.glob(pattern))

    print(f"Found {len(csv_files)} CSV files")

    #process in chunks to avoid memory issues

    first = True
    
    for i, csv_file in enumerate(csv_files):
        print(f"Processing {i + 1}? {len(csv_files)} : {csv_file}")

        df = pd.read_csv(csv_file)

        #we would convert the time stamp to datetimes
        if 'time' in df.columns:
            df['time'] = pd.to_datetime(df['time'], unit = 'ms')

        #write to parquet

        if first:
            df.to_parquet(output, engine='fastparquet', compression='snappy')
            first = False

        else: 
            df.to_parquet(output, engine='fastparquet', compression='snappy', append=True)

        del df

    print(f"saved to {output}")



if __name__ == "__main__":
    asyncio.run(main())
    

        




