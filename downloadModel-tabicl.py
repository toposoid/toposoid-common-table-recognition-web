import numpy as np
import pandas as pd
from tfm_embeddings import TabularEmbedder

embedder = TabularEmbedder("tabicl")

# Create dummy data (features X and target labels y) for the fit operation.
X_dummy = pd.DataFrame({
    "feature1": [1.0, 2.0, 3.0, 4.0],
    "feature2": [10, 20, 30, 40]
})
y_dummy = np.array([0, 1, 0, 1])

# Call `fit` (this is where the model download actually begins!).
print("Starting model download and initialization...")
embedder.fit(X_dummy, y_dummy)

print("Download and fit complete!")