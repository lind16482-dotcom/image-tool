import os
import gzip
import pandas as pd
from glob import glob
from itertools import chain

# 入出力フォルダ
input_folder = 'input/240324092501'
output_folder = 'output'
os.makedirs(output_folder, exist_ok=True)

# 抽出カラム
columns = [
    'display_name', 'timestamp', 'htr_pwr', 'c_inv_input_pwr',
    'ig_on_status', 'batt_v_total', 'batt_current', 'odometer',
    'obc_in_i', 'obc_in_v', 'chg_can_out_i', 'chg_can_out_v',
    'soc_disp', 'vehicle_status', 't_dial_sw_2', 'fsc',
    'longitude', 'latitude'
]

# t_dial_sw_2 の定義と対応するカラム名
dial_positions = {
    'dial_cool_6': 'Position 1 (Max Cool)/ POSITION_1_(MAX_COOL)',
    'dial_cool_5': 'Position 2 (Cool 5) / POSITION_2_(COOL_5)',
    'dial_cool_4': 'Position 3 (Cool 4) / POSITION_3_(COOL_4)',
    'dial_cool_3': 'Position 4 (Cool 3) / POSITION_4_(COOL_3)',
    'dial_cool_2': 'Position 5 (Cool 2) / POSITION_4_(COOL_2)',
    'dial_cool_1': 'Position 6 (Cool 1) / POSITION_6_(COOL_1)',
    'dial_neutral_0': 'Position 7 (ECO) / POSITION_7_(ECO)',
    'dial_heat_1': 'Position 8 (Hot 1) / POSITION_8_(HOT_1)',
    'dial_heat_2': 'Position 9 (Hot 2) / POSITION_9_(HOT_2)',
    'dial_heat_3': 'Position 10 (Hot 3) / POSITION_10_(HOT_3)',
    'dial_heat_4': 'Position 11 (Hot 4) / POSITION_11_(HOT_4)',
    'dial_heat_5': 'Position 12 (Hot 5) / POSITION_12_(HOT_5)',
    'dial_heat_6': 'Position 13 (Max Hot) / POSITION_13_(MAX_HOT)',
}

results = []

# .csv と .gz ファイル両方を取得
filepaths = list(chain(
    glob(os.path.join(input_folder, '*.csv')),
    glob(os.path.join(input_folder, '*.gz'))
))

for filepath in filepaths:
    open_func = gzip.open if filepath.endswith('.gz') else open
    try:
        with open_func(filepath, 'rt', encoding='utf-8') as f:
            header = f.readline().strip().split(',')
            second_line = f.readline().strip().split(',')
            df_head = dict(zip(header, second_line))
            if 'display_name' not in df_head or 'timestamp' not in df_head:
                continue
            display_name = df_head['display_name']
            date = df_head['timestamp'].split(' ')[0]
    except Exception:
        continue

    try:
        df = pd.read_csv(filepath, usecols=columns,
                         compression='gzip' if filepath.endswith('.gz') else None,
                         low_memory=False)
    except Exception:
        continue

    df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
    df = df.sort_values(by='timestamp')
    df['hour'] = df['timestamp'].dt.hour

    ig_on = df['ig_on_status'] == 'ON'
    ig_on_shifted = ig_on.shift(fill_value=False)
    igonCount = (ig_on & ~ig_on_shifted).sum()

    heatingAmount = df['htr_pwr'].sum(min_count=1) / 3600000
    coolingAmount = df['c_inv_input_pwr'].sum(min_count=1) / 3600000

    on_df = df[(df['ig_on_status'] == 'ON')]
    TotalEnergyConsumption = -1 * (on_df['batt_v_total'] * on_df['batt_current']).sum(min_count=1) / 3600000

    mileage = df['odometer'].max() - df['odometer'].min()

    obc_in_i = df['obc_in_i'].fillna(0)
    obc_in_v = df['obc_in_v'].fillna(0)
    chg_can_out_i = df['chg_can_out_i'].fillna(0)
    chg_can_out_v = df['chg_can_out_v'].fillna(0)
    charge1 = obc_in_i * obc_in_v
    charge2 = chg_can_out_i * chg_can_out_v
    chargeAmount = (charge1 + charge2).sum() / 3600000

    charge_hourly = {}
    for h in range(24):
        df_h = df[df['hour'] == h]
        if df_h.empty:
            charge_hourly[h] = 0
            continue
        obc_in_i_h = df_h['obc_in_i'].fillna(0)
        obc_in_v_h = df_h['obc_in_v'].fillna(0)
        chg_can_out_i_h = df_h['chg_can_out_i'].fillna(0)
        chg_can_out_v_h = df_h['chg_can_out_v'].fillna(0)
        charge1_h = obc_in_i_h * obc_in_v_h
        charge2_h = chg_can_out_i_h * chg_can_out_v_h
        charge_hourly[h] = (charge1_h + charge2_h).sum() / 3600000

    running_df = df[df['vehicle_status'] == 'running']
    SOC_tripstart = running_df['soc_disp'].iloc[0] if not running_df.empty else None
    SOC_tripend = running_df['soc_disp'].iloc[-1] if not running_df.empty else None

    # ig_on_status=ON のみ対象でダイヤル位置カウント
    df_on = df[df['ig_on_status'] == 'ON']
    dial_counts = {
        key: df_on['t_dial_sw_2'].fillna('').eq(value).sum() / 3600
        for key, value in dial_positions.items()
    }

    shift_D = (df['fsc'].fillna('') == 'PRNDL display rq. "D" / D').sum() / 3600
    shift_B = (df['fsc'].fillna('') == 'PRNDL display rq. "2" / TWO').sum() / 3600
    shift_eco = (df['fsc'].fillna('') == 'D3-range / D3').sum() / 3600

    record_count = len(running_df)
    longitude_count = running_df['longitude'].notna().sum()
    latitude_count = running_df['latitude'].notna().sum()

    OperatingTime = (df['ig_on_status'] == 'ON').sum() / 3600
    IdleTime = ((df['ig_on_status'] == 'ON') &
                (df['fsc'].fillna('') == 'PRNDL display rq. "P" / P')).sum() / 3600

    results.append({
        'display_name': display_name,
        'date': date,
        'igonCount': igonCount,
        'heatingAmount': heatingAmount,
        'coolingAmount': coolingAmount,
        'TotalEnergyConsumption': TotalEnergyConsumption,
        'mileage': mileage,
        'chargeAmount': chargeAmount,
        'SOC_tripstart': SOC_tripstart,
        'SOC_tripend': SOC_tripend,
        'record_count': record_count,
        'longitude_count': longitude_count,
        'latitude_count': latitude_count,
        'OperatingTime': OperatingTime,
        'IdleTime': IdleTime,
        **dial_counts,
        'shift_D': shift_D,
        'shift_B': shift_B,
        'shift_eco': shift_eco,
        **{f'chargeAmount_{h}': charge_hourly[h] for h in range(24)}
    })

summary_df = pd.DataFrame(results)
summary_df = summary_df.drop_duplicates()
summary_df.to_csv(os.path.join(output_folder, '240324092501_daysummary8.csv'), index=False)
