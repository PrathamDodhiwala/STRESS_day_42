# STRESS — Day 42 Banking Resilience Command Centre

[![Watch the demo](media/poster.jpg)](media/demo.mp4)

▶ **[Watch the demo video](media/demo.mp4)**

Synthetic educational bank; amounts INR crore, rates decimal. Not a regulatory compliance or real bank assessment.

## Windows PowerShell
From the extracted STRESS directory:
```powershell
cd backend
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn main:app --port 8000
```
Open http://localhost:8000. Use scenario selection, adjust eight shock sliders and run. Rates and growth are decimals (0.03 = 3%). The integrated cockpit and management action approximation update; other risk modules show selected supplied reference scenarios. CSV export contains original integrated scenarios, not custom simulations.

## Verification
3,744 integrated numerical field comparisons across 144 quarter rows, zero failures at 1e-7 tolerance. Maximum absolute difference 1.3643e-12. Python and JS syntax checked; HTTP smoke and invalid parameter checks passed. Original 49 reference files included. Browser rendering not verified. Adapted supplied financial methodology; no independent regulatory audit. Monte Carlo, standalone dynamic credit and liquidity models, full acceptance suite, PDF report, and management feedback simulation not implemented. Negative cash is unfunded deficit. Capital and coverage metrics are illustrative proxies. Frontend is HTML/CSS/JS, not Next.js.
