# import the necessary libraries
import os
import glob
import pandas as pd
import numpy as np

# -------------- Load the CO2 emissions dataset-----------------
data_path = glob.glob(os.path.join(os.path.dirname(__name__), 'data', '*data*.csv'))
continent_data = glob.glob(os.path.join(os.path.dirname(__name__), 'data', '*Continents*.csv'))
pip_df = pd.read_csv(data_path[0])
co2_df = pd.read_csv(data_path[1])
energy_df = pd.read_csv(data_path[2])
continent_df = pd.read_csv(continent_data[0])

# convert continent_df to dictionary for mapping
continent_df.columns = ['country', 'year', 'continent']
continent_dict = (
    continent_df.groupby('continent')['country']
    .unique()
    .apply(list)
    .to_dict()
)

# ------------- Exploratory Data Analysis ------------------
# # count the number of countries in each continent
# for continent, countries in continent_dict.items():
#     print(f"{continent}: {len(countries)} countries")

# # Print the countries of a particular continent
# print(continent_dict['Antarctica'])

# -------------- Data Merging and Cleaning -----------------
# Columns required from each dataset
co2_cols = ['country', 'year', 'coal_co2', 'gas_co2', 'methane', 'oil_co2', 'primary_energy_consumption', 'trade_co2']
energy_cols = ['country', 'year', 'population', 'gdp', 'coal_electricity', 'biofuel_electricity', 'electricity_demand', 'fossil_electricity', 'gas_electricity', 'nuclear_electricity', 'oil_electricity',
               'other_renewable_electricity', 'renewables_electricity', 'hydro_electricity']
pip_cols = ['country', 'year', 'mean']

# Merge datasets on country and year
df = pd.merge(co2_df[co2_cols], energy_df[energy_cols], on=['country', 'year'], how='inner')
df = pd.merge(df, pip_df[pip_cols], on=['country', 'year'], how='inner')

# convert year to datetime format
df['year'] = pd.to_datetime(df['year'], format='%Y')

# group by continent and calculate mean population and mean co2 emissions for each year
for continent, countries in continent_dict.items():
    df.loc[df['country'].isin(countries), 'continent'] = continent

# df2 = df[df['country'].isin(continent_dict.index.tolist())]

df_for_aggregation = df.drop(columns=['year', 'country', 'continent'])

df_grouped = df.groupby(['year', 'continent'])[df_for_aggregation.columns].mean().reset_index()

# subset each year and save as separate csv files
years = df_grouped['year'].dt.year.unique()
for year in years:
    df_year = df_grouped[df_grouped['year'].dt.year == year]
    output_path = os.path.join(os.path.dirname(__name__), f'out/agg_data_{year}.csv')
    if not os.path.exists(os.path.dirname(output_path)):
        os.makedirs(os.path.dirname(output_path))
    df_year.to_csv(output_path, index=False)