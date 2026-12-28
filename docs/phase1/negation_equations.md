# Negation Equations Reference

For a $W$-bit signed two's-complement integer $X \in [-2^{W-1}, 2^{W-1}-1]$, let $X_u = X \bmod 2^W$ be its $W$-bit unsigned bit-vector.

## 1. Exact Two's-Complement Negation
$$Y_{\text{exact}, u} = (\sim X_u + 1) \bmod 2^W$$
$$Y_{\text{exact}} = \text{sign\_extend}_W(Y_{\text{exact}, u})$$

## 2. One's-Complement Negation
$$Y_{\text{ones}, u} = (\sim X_u) \bmod 2^W$$
$$Y_{\text{ones}} = \text{sign\_extend}_W(Y_{\text{ones}, u}) = -X - 1 \quad (\text{for } X \neq -2^{W-1})$$

## 3. Truncated-Carry Negation (TCN)
Given truncation parameter $m \in \{0, 1, \dots, W\}$:
$$\text{low\_mask} = 2^m - 1, \quad \text{high\_mask} = (2^W - 1) \oplus \text{low\_mask}$$
$$X_{\text{low}} = X_u \mathbin{\&} \text{low\_mask}, \quad X_{\text{high}} = X_u \mathbin{\&} \text{high\_mask}$$
$$Y_{\text{TCN}, u}(X, m) = \big((\sim X_{\text{high}}) \mathbin{\&} \text{high\_mask}\big) \;\big|\; \big((-X_{\text{low}}) \mathbin{\&} \text{low\_mask}\big)$$
- Error: $0$ when $X_{\text{low}} \neq 0$; $-2^m$ when $X_{\text{low}} = 0$.

## 4. Corrected Truncated-Carry Negation (CTCN)
For $m \in \{1, \dots, W-1\}$:
$$c_{\text{out}}(X, m) = \begin{cases} 1 & \text{if } X_{\text{low}} = 0 \\ 0 & \text{if } X_{\text{low}} \neq 0 \end{cases}$$
$$Y_{\text{CTCN}, u}(X, m) = \big(Y_{\text{TCN}, u}(X, m) + c_{\text{out}}(X, m) \cdot 2^m\big) \bmod 2^W$$
- For $m = 0$: $Y_{\text{CTCN}}(X, 0) = Y_{\text{ones}}(X)$.
- For $m = W$: $Y_{\text{CTCN}}(X, W) = Y_{\text{exact}}(X)$.
