# Biblioteca de Medidas DAX

Tabla principal: `Datos_Limpios` · Calendario: `Calendario`

---

## Básicas

```dax
Total Ventas =
SUMX(Datos_Limpios,
    Datos_Limpios[unidades] * Datos_Limpios[precio_unitario] * (1 - Datos_Limpios[descuento_pct] / 100))
```

```dax
Total Unidades = SUM(Datos_Limpios[unidades])
```

```dax
Ticket Promedio = DIVIDE([Total Ventas], COUNTROWS(Datos_Limpios), 0)
```

```dax
Margen Bruto % =
DIVIDE(
    SUMX(Datos_Limpios,
        (Datos_Limpios[precio_unitario] * (1 - Datos_Limpios[descuento_pct]/100) - Datos_Limpios[costo_unitario])
        * Datos_Limpios[unidades]),
    [Total Ventas], 0) * 100
```

```dax
Satisfacción Promedio = AVERAGE(Datos_Limpios[satisfaccion_cliente])
```

```dax
Días Entrega Promedio = AVERAGE(Datos_Limpios[dias_entrega])
```

---

## Tiempo

```dax
Ventas Mes Anterior = CALCULATE([Total Ventas], PREVIOUSMONTH(Calendario[Date]))
```

```dax
Ventas MoM% =
VAR a = [Total Ventas]  VAR b = [Ventas Mes Anterior]
RETURN DIVIDE(a - b, b, BLANK()) * 100
```

```dax
Ventas YoY% =
VAR a = [Total Ventas]  VAR b = CALCULATE([Total Ventas], SAMEPERIODLASTYEAR(Calendario[Date]))
RETURN DIVIDE(a - b, b, BLANK()) * 100
```

```dax
Ventas Acumuladas YTD = CALCULATE([Total Ventas], DATESYTD(Calendario[Date]))
```

```dax
Ventas Acumuladas MTD = CALCULATE([Total Ventas], DATESMTD(Calendario[Date]))
```

---

## Ranking

```dax
Ranking Producto =
RANKX(ALL(Datos_Limpios[producto]), [Total Ventas], , DESC, DENSE)
```

```dax
Top 3 Productos = IF([Ranking Producto] <= 3, [Total Ventas], BLANK())
```

```dax
Producto Mejor Vendido =
CALCULATE(
    FIRSTNONBLANK(Datos_Limpios[producto], 1),
    TOPN(1, ALL(Datos_Limpios[producto]), [Total Ventas], DESC))
```

```dax
Ranking Vendedor =
RANKX(ALL(Datos_Limpios[vendedor]), [Total Ventas], , DESC, DENSE)
```

---

## Estadísticas

```dax
Promedio Móvil 3 Meses =
CALCULATE(
    [Total Ventas],
    DATESINPERIOD(Calendario[Date], LASTDATE(Calendario[Date]), -3, MONTH)) / 3
```

```dax
% Ventas sobre Total =
DIVIDE([Total Ventas], CALCULATE([Total Ventas], ALL(Datos_Limpios)), 0) * 100
```

```dax
Descuento Promedio % = AVERAGE(Datos_Limpios[descuento_pct])
```

---

## Cómo usar
1. Panel **Campos** → clic derecho sobre `Datos_Limpios` → **Nueva medida**.
2. Pegar el DAX y confirmar con ✓.
3. Usar `DIVIDE()` siempre en lugar de `/` para evitar divisiones por cero.
4. Organizar medidas en una tabla vacía dedicada para mayor orden.
