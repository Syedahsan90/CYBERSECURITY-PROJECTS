#step#1 import libraries

import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix
from imblearn.over_sampling import SMOTE
import seaborn as sns
import matplotlib.pyplot as plt

# Step 2: LOADING THe DAtA
df = pd.read_csv('creditcard.csv')

print("Shape:", df.shape)
print(df['Class'].value_counts())

# Step 3: Features And The target
X = df.drop('Class', axis=1)
y = df['Class']

# Step 4: Train/Test split
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42)
print("Train:", X_train.shape, "Test:", X_test.shape)

# Step 5: SMOTE - imbalance fix
smote = SMOTE(random_state=42)
X_train, y_train = smote.fit_resample(X_train, y_train)
print("SMOTE done!")
print(pd.Series(y_train).value_counts())

# Step 6: model traiInng
model = RandomForestClassifier(n_estimators=100, random_state=42)
model.fit(X_train, y_train)
print("Model is ready!")

# Step 7: Results
y_pred = model.predict(X_test)
print(classification_report(y_test, y_pred, target_names=['Normal','Fraud']))
cm = confusion_matrix(y_test, y_pred)
sns.heatmap(cm, annot=True, fmt='d', cmap='Blues')
plt.xlabel("Predicted")
plt.ylabel("Actual")
plt.title("Confusion Matrix")
plt.show()