import os
import glob
import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LinearRegression, LassoCV, Lasso
from sklearn.model_selection import train_test_split
from sklearn.metrics import root_mean_squared_error

data_path = glob.glob(os.path.join(os.path.dirname(__name__), 'out', '*data.csv'))
df = pd.read_csv(data_path[0])

# Group by year and select all rows with non-null co2 values for all continents
# df_grouped = df.groupby('year').filter(lambda x: x['temperature_change_from_co2'].dropna().shape[0] == x.shape[0])
# df_grouped = df.groupby('year').filter(lambda x: x.isnull().any(axis=1).sum() == 0)

# Cleaning and imputing missing values
# calculating completeness of each column
completeness = df.isnull().sum() / len(df)
completeness_percentage = 1 - completeness

# Identifying columns with more than 80% completeness
columns_to_keep = completeness_percentage[completeness_percentage >= 0.7].index.tolist()
columns_to_keep.extend(['year', 'continent'])
columns_to_keep = list(set(columns_to_keep))

# Filter the DataFrame
df_filtered = df[columns_to_keep]

# Identify numerical columns for imputation
numeric_cols_for_imputation = df_filtered.select_dtypes(include=np.number).columns.tolist()
# Remove grouping/categorical columns from the imputation list
imputation_cols = [col for col in numeric_cols_for_imputation if col not in ['year']]
# calculate mean for each column to be imputed
# continent_means = df_filtered.groupby('continent')[imputation_cols].mean()
# Function to impute missing values with country-specific means
df_imputed = df_filtered.copy()
df_imputed[imputation_cols] = df_filtered[imputation_cols].fillna(
    df_filtered.groupby('continent')[imputation_cols].transform('mean')
)


# Iterate through each continent and carry out Lasso regression and fit model
for continent, group_df in df_imputed.groupby('continent'):
    # Create the feature and target variables
    X = group_df.drop(columns=['continent', 'gdp'])
    y = group_df['gdp']

    # Standardize the features
    scaler = StandardScaler()
    X_scaled_array = scaler.fit_transform(X)
    X_scaled = pd.DataFrame(X_scaled_array, columns=X.columns, index=X.index)

    # Do lasso CV if X has more than 5 features
    # data is highly correlated hence dimensionality reduction is impossible <----- To check this out
    if X_scaled.shape[1] > 5:
        # carry out Lasso CV to determine best alpha value
        lasso = LassoCV(cv=10, max_iter=100000, tol=1e-3).fit(X_scaled, y)
        best_alpha = lasso.alpha_
        lasso_model = Lasso(alpha=best_alpha, max_iter=100000, tol=1e-3)
        lasso_model_coef = lasso_model.fit(X_scaled, y).coef_
        feature_name = X_scaled.columns
        select_features = feature_name[lasso_model_coef != 0]
        X_selected = X_scaled[select_features]
    else:
        X_selected = X_scaled

    # X_selected = X_scaled  
    # Split the data into training and testing sets
    X_train, X_test, y_train, y_test = train_test_split(X_selected, y, test_size=0.2, random_state=42)
    
    # Fit the linear regression model
    model = LinearRegression()
    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)
    rmse = root_mean_squared_error(y_test, y_pred)

    # Prepare data for output csv
    coefficients = model.coef_
    feature_names = X_selected.columns
    coef_df = pd.DataFrame({'Feature': feature_names, 'Coefficient': coefficients})
    new_row = pd.DataFrame([{'Feature': 'RMSE', 'Coefficient': rmse}])
    coef_df = pd.concat([coef_df, new_row], ignore_index=True)
    output_path = os.path.join(os.path.dirname(__name__), f'out/regression/regression_{continent}.csv')
    if not os.path.exists(os.path.dirname(output_path)):
        os.makedirs(os.path.dirname(output_path))
    coef_df.to_csv(output_path, index=False)