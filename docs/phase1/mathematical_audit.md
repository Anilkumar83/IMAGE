# Mathematical Audit

## 1. Sobel Convolution vs. Correlation Discrepancy (Resolved)
- **Observation**: In `src/sobel_gradient.py`, `scipy.ndimage.convolve(img_int, GX_KERNEL)` performs mathematical **convolution** (which flips the kernel 180°), yielding `Gx = (p00 + 2*p10 + p20) - (p02 + 2*p12 + p22)`.
- **RTL Behavior**: `hardware/rtl/sobel_gx.v` computes `(p02 + 2*p12 + p22) - (p00 + 2*p10 + p20)` and `sobel_gy.v` computes `(p20 + 2*p21 + p22) - (p00 + 2*p01 + p02)`, which is **2D correlation** (applying the kernel directly without flipping).
- **Resolution**: Standard image-processing / hardware Sobel implementations apply the kernel directly (correlation). We will standardize `sobel_gradient.py` to use correlation (matching RTL orientation) and document both convolution and correlation explicitly, with unit tests verifying exact agreement with RTL equations.

## 2. Four Negation Architectures (Width $W$, Two's-Complement Signed)
Let $X_u = X \bmod 2^W$ be the $W$-bit unsigned bit-pattern of signed integer $X \in [-2^{W-1}, 2^{W-1}-1]$.

1. **Exact Two's-Complement Negation**:
   $$Y = -X \quad (\text{in } W\text{-bit hardware: } Y_u = (\sim X_u + 1) \bmod 2^W)$$
   Note: For the most-negative $W$-bit value $X = -2^{W-1}$ (e.g., $-1024$ for $W=11$), $+2^{W-1}$ cannot be represented in $W$-bit signed two's complement and wraps to $-2^{W-1}$ in $W$-bit hardware, whereas in wider Python `int32` it equals $+1024$. For 8-bit Sobel gradients ($[-1020, +1020]$), $-1024$ never occurs, but standalone $W$-bit negation tests must document and test this endpoint explicitly.

2. **One's-Complement Negation**:
   $$Y_u = (\sim X_u) \bmod 2^W = (2^W - 1) \oplus X_u$$
   Signed error relative to exact $W$-bit negation: $Y - (-X) = -1$ for all $X \neq -2^{W-1}$.

3. **Truncated-Carry Negation (TCN, parameter $m \in \{0, \dots, W\}$)**:
   Split $X_u$ into lower $m$ bits $X_{\text{low}} = X_u \bmod 2^m$ and upper $W-m$ bits $X_{\text{high}} = X_u - X_{\text{low}}$:
   $$Y_{\text{TCN}, u}(X, m) = \big((\sim X_{\text{high}}) \mathbin{\&} \text{high\_mask}\big) \;\big|\; \big((-X_{\text{low}}) \bmod 2^m\big)$$
   - When $m = 0$: reduces to One's Complement.
   - When $m = W$: equals Exact Two's-Complement Negation.
   - For $1 \le m < W$: exact whenever $X_{\text{low}} \neq 0$; underestimates by $2^m$ whenever $X_{\text{low}} = 0$ (carry from bit $m-1$ to bit $m$ is dropped).

4. **Corrected Truncated-Carry Negation (CTCN, parameter $m$)**:
   - **Discrepancy resolved**: Earlier comments in `negation_methods.py` had stated `carry_out = 1 if x_low != 0` before being corrected. By binary arithmetic:
     $$(-X_{\text{low}})_{m\text{-bit}} = (\sim X_{\text{low}})_m + 1$$
     A carry exits bit $m-1$ into bit $m$ **if and only if** $X_{\text{low}} = 0$ (since $\sim 0_m + 1 = 2^m$). When $X_{\text{low}} \neq 0$, the $+1$ is absorbed within bits $[m-1:0]$ and no carry exits bit $m-1$ — meaning TCN's bit-flip of the upper bits is already exact for $X_{\text{low}} \neq 0$.
   - Therefore, for $m > 0$:
     $$c_{\text{out}} = \begin{cases} 1 & \text{if } (X_u \mathbin{\&} (2^m - 1)) = 0 \\ 0 & \text{otherwise} \end{cases}$$
     $$Y_{\text{CTCN}, u}(X, m) = \big(Y_{\text{TCN}, u}(X, m) + c_{\text{out}} \cdot 2^m\big) \bmod 2^W$$
   - Consequently, for $m \ge 1$, $Y_{\text{CTCN}}(X, m)$ eliminates the dropped-carry error on all inputs in $[-2^{W-1}+1, 2^{W-1}-1]$ (in combinational arithmetic, CTCN with $m \ge 1$ is mathematically exact while reducing the carry chain from $W$ bits to $m$ bits plus an $m$-input NOR-gate carry predictor + incrementer at bit $m$).
   - Note for $m = 0$: there are 0 lower bits, so by convention `CTCN(m=0)` acts as the uncorrected `m=0` baseline (One's Complement), whereas `m=1..W-1` apply the $m$-bit NOR correction. Both conventions are documented clearly.
