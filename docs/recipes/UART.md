---
tags: [picocalc, recipe, uart]
---

# UART monitor / echo

## Wiring

- TX → **GP21**, RX → **GP28**

## Shell

```
uartmon 5
run apps/uart_echo.py
```
