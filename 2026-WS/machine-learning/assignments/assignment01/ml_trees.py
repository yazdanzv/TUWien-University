"""Complete the numbered exercises without changing the API.

Part 1: classification helpers and leaves, splits, recursion, and traversal.
Part 2: variance and regression leaves, reusing the completed tree.
Part 3: random features, bootstrap training, and majority voting.

Complete each part in order. Parts 1 and 2 use max_features=None, so the
Part 3 feature-sampling exercise does not block them. Run each part's tests
separately; unfinished later parts should not affect completed earlier parts.
"""

import numpy as np


def entropy(y):
    """Class entropy in bits: -sum(p * log2(p))."""
    if len(y) == 0:
        return 0.0
    labels, counts = np.unique(y, return_counts=True)
    # 1.1: Convert class counts to probabilities and compute Shannon
    # entropy H(y) = -sum_k p_k * log2(p_k). Return a Python float.
    # np.unique includes only observed classes, so these counts are positive.
    probabilities = counts / counts.sum()
    return float(-np.sum(probabilities * np.log2(probabilities)))


def variance(y):
    """Population variance: the MSE of predicting the mean."""
    if len(y) == 0:
        return 0.0
    # 2.1: Return the mean squared deviation from the target mean.
    # Use population normalization (divide by n, not n - 1).
    targets = np.asarray(y, dtype=float)
    mean = np.mean(targets)
    return float(np.mean((targets - mean) ** 2))


def majority_class(y):
    """Most frequent label; ties go to the first label in sorted order."""
    labels, counts = np.unique(y, return_counts=True)
    # 1.2: Return the label with the largest count, not the count itself.
    # labels is sorted; choose the first maximum to break ties consistently.
    return labels[np.argmax(counts)]


def _training_data(X, y):
    """Check the basic assumptions shared by trees and forests."""
    X = np.asarray(X, dtype=float)
    y = np.asarray(y)
    if X.ndim != 2 or X.shape[0] == 0 or X.shape[1] == 0:
        raise ValueError("X must be a nonempty 2-D numerical array")
    if y.ndim != 1 or len(y) != len(X):
        raise ValueError("y must be 1-D with one target per row of X")
    if not np.all(np.isfinite(X)):
        raise ValueError("X must contain finite values")
    if y.dtype.kind not in "biufUS":
        raise ValueError("y must contain numeric or string labels")
    if y.dtype.kind in "biuf" and not np.all(np.isfinite(y)):
        raise ValueError("y must contain finite values")
    return X, y


class Node:
    """A leaf stores a value; an internal node stores a split and two children."""

    def __init__(self, value=None, feature_index=None, threshold=None,
                 left=None, right=None, gain=0.0):
        self.value = value
        self.feature_index = feature_index
        self.threshold = threshold
        self.left = left
        self.right = right
        self.gain = gain

    def is_leaf(self):
        return self.feature_index is None


class DecisionTree:
    """Binary tree for task='classification' or task='regression'.

    max_depth counts edges from the root; None allows unlimited depth.
    min_samples_split limits parent size; min_samples_leaf limits child size.
    min_gain is the minimum local impurity reduction (zero allows XOR).
    max_features is None for all features, or an integer count sampled anew
    at each node. random_state is an integer seed for repeatable fitting.
    """

    def __init__(self, task="classification", max_depth=None,
                 min_samples_split=2, min_samples_leaf=1, min_gain=0.0,
                 max_features=None, random_state=None):
        if task not in ("classification", "regression"):
            raise ValueError("task must be 'classification' or 'regression'")
        if max_depth is not None and max_depth < 0:
            raise ValueError("max_depth must be nonnegative or None")
        if min_samples_split < 2 or min_samples_leaf < 1 or min_gain < 0:
            raise ValueError("Need min_samples_split >= 2, min_samples_leaf >= 1, min_gain >= 0")
        self.task = task
        self.max_depth = max_depth
        self.min_samples_split = min_samples_split
        self.min_samples_leaf = min_samples_leaf
        self.min_gain = min_gain
        self.max_features = max_features
        self.random_state = random_state
        self.root = None

    def fit(self, X, y):
        X, y = _training_data(X, y)
        if self.task == "regression":
            y = y.astype(float)
        self.n_features = X.shape[1]
        if self.max_features is not None:
            if (not isinstance(self.max_features, (int, np.integer))
                    or not 1 <= self.max_features <= self.n_features):
                raise ValueError("max_features must be None or an integer from 1 to n_features")
        self.target_dtype = y.dtype
        self.rng = np.random.default_rng(self.random_state)
        self.root = self._build_tree(X, y, depth=0)
        return self

    def _impurity(self, y):
        if self.task == "classification":
            return entropy(y)
        return variance(y)

    def _leaf_value(self, y):
        if self.task == "classification":
            # 1.3: Return the classification leaf prediction by reusing
            # majority_class (exercise 1.2). This branch must work on its own.
            return majority_class(y)
        # 2.2: Return the mean target as a Python float for regression.
        # Completing this branch must not change classification behavior.
        return float(np.mean(y))

    def _best_split(self, X, y):
        """Return (feature, threshold, gain), or (None, None, -inf) if no split.

        Exact gain ties keep the first candidate: features and thresholds
        must be visited in increasing order. Zero-gain splits are allowed.
        """
        features = range(X.shape[1])
        if self.max_features is not None:
            # 3.1: Replace features with a random subset of column indices.
            # Draw self.max_features distinct indices WITHOUT replacement using
            # self.rng, then sort them. Draw a fresh subset on EVERY call.
            # Use the provided RNG so fixed random_state values stay repeatable.
            # Leave this for Part 3: max_features=None uses all features in
            # Parts 1 and 2 without entering this branch.
            features = np.sort(self.rng.choice(
                X.shape[1], size=self.max_features, replace=False
            ))

        parent_impurity = self._impurity(y)
        best_feature, best_threshold, best_gain = None, None, -np.inf
        for feature in features:
            values = np.unique(X[:, feature])
            # 1.4a: Assign thresholds: the midpoints between adjacent
            # distinct values. A constant column should produce no thresholds.
            thresholds = (values[:-1] + values[1:]) / 2
            for threshold in thresholds:
                left = X[:, feature] <= threshold
                right = ~left
                n_left, n_right = np.sum(left), np.sum(right)
                if n_left < self.min_samples_leaf or n_right < self.min_samples_leaf:
                    continue
                # 1.4b: Compute gain using self._impurity on each child's
                # targets. Weight each child by its fraction of node samples:
                # gain = parent impurity - weighted child impurity.
                # This must work for both tasks. Clamp small negative rounding
                # errors to zero; the theoretical reduction is nonnegative.
                weighted_impurity = (
                    n_left / len(y) * self._impurity(y[left])
                    + n_right / len(y) * self._impurity(y[right])
                )
                gain = max(0.0, parent_impurity - weighted_impurity)

                # 1.4c: Compare gain with best_gain and update all three
                # best_* variables when this split is strictly better.
                # Keep the earlier candidate on a tie; allow a gain of zero.
                if gain > best_gain:
                    best_feature, best_threshold, best_gain = feature, threshold, gain
        return best_feature, best_threshold, best_gain

    def _build_tree(self, X, y, depth):
        if (len(np.unique(y)) == 1
                or len(y) < self.min_samples_split
                or len(y) < 2 * self.min_samples_leaf
                or (self.max_depth is not None and depth >= self.max_depth)):
            return Node(value=self._leaf_value(y))

        feature, threshold, gain = self._best_split(X, y)
        if feature is None or gain < self.min_gain:
            return Node(value=self._leaf_value(y))

        left = X[:, feature] <= threshold
        # 1.5a: Build left_child and right_child recursively using the
        # matching rows of X and y. Increase depth by one for both children.
        # The Boolean mask left is provided; its complement selects the right.
        left_child = self._build_tree(X[left], y[left], depth + 1)
        right_child = self._build_tree(X[~left], y[~left], depth + 1)

        # 1.5b: Return an internal Node storing the selected feature,
        # threshold, gain, and the two child nodes. Leaf creation and stopping
        # conditions above are already implemented; keep them unchanged.
        return Node(feature_index=feature, threshold=threshold, gain=gain,
                    left=left_child, right=right_child)

    def _predict_one(self, row):
        node = self.root
        while not node.is_leaf():
            # 1.6: Follow one branch at a time using this node's feature
            # and threshold. Equality must go left, just as during training.
            # Update node on every iteration until a leaf is reached.
            if row[node.feature_index] <= node.threshold:
                node = node.left
            else:
                node = node.right
        return node.value

    def predict(self, X):
        if self.root is None:
            raise ValueError("Call fit before predict")
        X = np.asarray(X, dtype=float)
        if X.ndim != 2 or X.shape[1] != self.n_features:
            raise ValueError("X must be 2-D with the same feature count as the training data")
        if not np.all(np.isfinite(X)):
            raise ValueError("X must contain finite values")
        return np.array([self._predict_one(row) for row in X], dtype=self.target_dtype)


class RandomForestClassifier:
    """Bootstrap classification trees and combine their majority votes.

    max_features=None uses floor(sqrt(n_features)), with a minimum of one.
    Other tree parameters have the same meaning as in DecisionTree.
    """

    def __init__(self, n_estimators=10, max_depth=None, min_samples_split=2,
                 min_samples_leaf=1, min_gain=0.0, max_features=None,
                 random_state=None):
        if not isinstance(n_estimators, (int, np.integer)) or n_estimators < 1:
            raise ValueError("n_estimators must be a positive integer")
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.min_samples_split = min_samples_split
        self.min_samples_leaf = min_samples_leaf
        self.min_gain = min_gain
        self.max_features = max_features
        self.random_state = random_state
        self.trees = []
        self.bootstrap_indices = []

    def fit(self, X, y):
        X, y = _training_data(X, y)
        rng = np.random.default_rng(self.random_state)
        max_features = self.max_features
        if max_features is None:
            max_features = max(1, int(np.sqrt(X.shape[1])))
        self.trees = []
        self.bootstrap_indices = []
        for _ in range(self.n_estimators):
            # 3.2: Assign indices: draw len(X) row indices uniformly WITH
            # replacement using rng. Each tree needs a new bootstrap sample.
            # Make this draw before the provided seed draw below so that RNG
            # consumption follows the reference implementation's order.
            indices = rng.integers(0, len(X), size=len(X))
            tree_seed = int(rng.integers(0, 1_000_000_000))
            tree = DecisionTree(
                task="classification", max_depth=self.max_depth,
                min_samples_split=self.min_samples_split,
                min_samples_leaf=self.min_samples_leaf, min_gain=self.min_gain,
                max_features=max_features, random_state=tree_seed,
            )
            # 3.3: Fit tree using the sampled rows and matching targets.
            # Store the trained tree in self.trees and its row indices in
            # self.bootstrap_indices. Keep the provided tree parameters and
            # per-tree seed; feature subsampling happens inside DecisionTree.
            tree.fit(X[indices], y[indices])
            self.trees.append(tree)
            self.bootstrap_indices.append(indices)
        return self

    def predict(self, X):
        if not self.trees:
            raise ValueError("Call fit before predict")
        predictions = []
        for tree in self.trees:
            # 3.4a: Predict all rows of X with this tree and append the
            # prediction vector. The final array has shape (n_trees, n_rows).
            predictions.append(tree.predict(X))
        predictions = np.array(predictions)
        # Each column contains all tree votes for one input row.
        result = []
        for votes in predictions.T:
            # 3.4b: Append the majority class of these votes to result.
            # Reuse exercise 1.2 so ties follow the same sorted-label rule.
            result.append(majority_class(votes))
        return np.array(result, dtype=predictions.dtype)
