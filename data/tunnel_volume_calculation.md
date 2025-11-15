# BLOM Tulotunnelin Tilavuuden Laskenta Pintamittauksen Perusteella

## Toteutus prosessiautomaatiojärjestelmässä

**Mittaus:** 3D1-LC001:av

## Vakioiden määrittelyt

### 1. Tulotunnelin yksinkertaistetut mitat

- a. Leveys 5 m
- b. Korkeus 5,5 m
- c. Pituus 8200 m

### 2. Pinnankorkeuden rajat

- a. Raja 1: 0,4 m
- b. Raja 2: 5,9 m
- c. Raja 3: 8,6 m
- d. Raja 4: 14,1 m

## Tilavuusrajat

| Case | Pinnankorkeus (m) | Ylärajaa vastaava maksimitilavuus (m³) |
| ---- | ----------------- | -------------------------------------- |
| Va   | < 0,4             | 350                                    |
| Vb   | 0,4 – 5,9         | 75 975                                 |
| Vc   | 5,9 – 8,6         | 150 225                                |
| Vd   | 8,6 – 14,1        | 225 850                                |

## Pintamuuttujan X laskenta

- Vbx = LC001 – Raja 1
- Vcx = LC001 – Raja 2
- Vdx = LC001 – Raja 3

## Laskentakaavat

### Case 1: LC001 < Raja 1 (Va)

```
Tulotunnelin vesimäärä = 350 m³
```

### Case 2: Raja 1 < LC001 < Raja 2 (Vb)

```
Tulotunnelin vesimäärä = (((1000 * Vbx * Vbx) / 2) * 5) + 350
```

### Case 3: Raja 2 < LC001 < Raja 3 (Vc)

```
Tulotunnelin vesimäärä = (5500 * Vcx * 5) + 75975
```

### Case 4: Raja 3 < LC001 < Raja 4 (Vd)

```
Tulotunnelin vesimäärä = (((5,5 * 5500 / 2) – ((5,5 - Vdx) * (5,5 - Vdx) * 1000 / 2)) * 5) + 150225
```
