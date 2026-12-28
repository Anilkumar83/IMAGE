# Arithmetic Reference & Edge-Detection Equations

## 1. Sobel Operator (2D Correlation, Matching RTL)
For an 8-bit grayscale image $I(r, c) \in [0, 255]$:
$$G_x(r, c) = \big(I(r-1,c+1) + 2I(r,c+1) + I(r+1,c+1)\big) - \big(I(r-1,c-1) + 2I(r,c-1) + I(r+1,c-1)\big)$$
$$G_y(r, c) = \big(I(r+1,c-1) + 2I(r+1,c) + I(r+1,c+1)\big) - \big(I(r-1,c-1) + 2I(r-1,c) + I(r-1,c+1)\big)$$
Range: $G_x, G_y \in [-1020, +1020]$.

## 2. Absolute Value & Edge Magnitude
$$|G|_{\text{approx}} = \begin{cases} G & \text{if } G \ge 0 \\ \text{Negate}_{\text{approx}}(G) & \text{if } G < 0 \end{cases}$$
$$M = |G_x|_{\text{approx}} + |G_y|_{\text{approx}} \in [0, 2040]$$

## 3. Error Metrics
- $\text{MAE} = \frac{1}{N} \sum |Y_{\text{approx}} - Y_{\text{exact}}|$
- $\text{MSE}_{\text{arith}} = \frac{1}{N} \sum (Y_{\text{approx}} - Y_{\text{exact}})^2$
- $\text{MRE} = \frac{1}{N_{\neq 0}} \sum_{Y_{\text{exact}} \neq 0} \frac{Y_{\text{approx}} - Y_{\text{exact}}}{|Y_{\text{exact}}|}$
- $\text{MRED} = \frac{1}{N_{\neq 0}} \sum_{Y_{\text{exact}} \neq 0} \frac{|Y_{\text{approx}} - Y_{\text{exact}}|}{|Y_{\text{exact}}|}$
- $\text{PSNR} = 10 \log_{10}\left(\frac{255^2}{\text{MSE}_{\text{img}}}\right)$ ($\infty$ when $\text{MSE}_{\text{img}} = 0$)
