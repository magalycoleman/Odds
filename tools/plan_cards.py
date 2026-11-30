"""Planning cards for the factory page (Plan tab, top section).

Maggie, November 30, 2026: the planning view shows late POs plus the current week (Monday to Sunday),
grouped by CPS, one card per OF. This script writes one row per PO; the page groups them into OF cards
and adds the floor stages (prendas_etapas), pieces on floor and last scan (prendas_of / ordenes_exf),
the swatch (muestras) and the accesorios status (plan_pos) at draw time.

Usage: python3 -I tools/plan_cards.py <wip_cards.json> <today YYYY-MM-DD> [out_plan_tarjetas.json]
wip_cards.json = WIP table (base appSIArDLvNnJqV0m, table tblTRyhEtTkiwm6uO), PO Status not In Transit or
Delivered, with these fields (list_records_for_table result saved as is):
  fldaW3eA1EiCnWzwq PO No, fld1yOntZ6nlM6Dv8 OF, fldNFSSOYaWiGZdCQ Label (Matrix), fldNEwm0LAC6ntnFf Label,
  fldpdIj32J5qPZbZT Season, fldOmgxSUkAvWsSjl Style No, fldS2kAkKZtZwOLfy Color, fldTh1u7viIjuIP2M Qty,
  fldODhCKQl5k1d4I8 Ex-Factory Date, fldHnMdIBYDEdxBX0 Production Plan Date (Maru), fldoqvCqeYOq5VTT8 Start INDC,
  fldD8co79Vsnh4W2d End INDC, fldF2tIyK5AIJASfN Class Code*Color, fldLOezSOgEGHFiAt Retail Regular,
  fldujXkQZ3rTpnkMW Retail Big & Tall, fldtBonLC7PnNXVNS Qty Cut, fldTd7d18LxkNhZsA Box Ship Mode,
  fldjF68L6yTefCfTo Warehouse, fldKAUSZOspkDi49t Pattern Ready (Patterns), fldcPhYah75C4ZK5z CPS,
  fldsB9ttH3VmAJ8ig Complejidad (Matrix), flddo9WdbVdgCPyze Hilo (Matrix), fld4Lny4PyEU6sSHt Key (Matrix),
  fldyIs7Vjz9OsRN5y Stage, fldH8umxRFCfP6Iio PO Status, flduTPPgffd883YgF Exported Date, fld9cFxbjBVyi0pg7 Invoices (link to the Invoices tab), fld24OtxDJwjlKYwo Cancelled (Factory), fldyvG6vO9P39QzSM Change Log, fldQFYyEfiQLxhvFm EFL Booking #, fldSm2rRsksJ8daKe Booking Cut-off, fldM2HUdnYxtsObWF Sailing Date
"""
import json, sys, re, datetime as dt

src, today = sys.argv[1], dt.date.fromisoformat(sys.argv[2])
out = sys.argv[3] if len(sys.argv) > 3 else 'out_plan_tarjetas.json'
MON = today - dt.timedelta(days=today.weekday())
SUN = MON + dt.timedelta(days=6)
MES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']


def vals(v):
    """Plain list of values from a cell (lookup, select, list or scalar)."""
    if v is None:
        return []
    if isinstance(v, dict):
        if 'valuesByLinkedRecordId' in v:
            r = []
            for x in v['valuesByLinkedRecordId'].values():
                r.extend(x if isinstance(x, list) else [x])
            return [x.get('name', x) if isinstance(x, dict) else x for x in r]
        if 'name' in v:
            return [v['name']]
        return []
    if isinstance(v, list):
        return [x.get('name', x) if isinstance(x, dict) else x for x in v]
    return [v]


def one(v):
    x = [str(a) for a in vals(v) if a not in (None, '')]
    return x[0] if x else ''


def d(s):
    return dt.date.fromisoformat(str(s)[:10]) if s else None


recs = json.load(open(src))['records']
rows = []
for r in recs:
    c = r['cellValuesByFieldId']
    if one(c.get('fldyIs7Vjz9OsRN5y')) in ('Shipped', 'Packed, waiting to ship'):
        continue
    # Shipped = an invoice linked in the Invoices tab, Exported Date filled (the day Damary sends the DUCA and shipping documents, from the booking
    # thread in Maru's email) or PO Status In Transit / Delivered (Maggie, November 30, 2026: the view shows
    # everything not shipped; 26 POs exported November 13-27 were still showing as late because TBI's WIP said Booked).
    if c.get('fld24OtxDJwjlKYwo'):  # Cancelled (Factory): Tesla ticks it when a PO line is cancelled (November 26, 2026)
        continue
    # TBI's factory comment copied into the Change Log can say the PO shipped inside another PO, e.g. PO 095422
    # "(New Store PO) Shipped in the Bulk PO 093200 ... container SMLU 846628 7" (Maggie, November 30, 2026).
    if re.search(r'shipped in (the )?bulk po|shipped in container', str(c.get('fldyvG6vO9P39QzSM') or ''), re.I):
        continue
    if c.get('flduTPPgffd883YgF') or c.get('fld9cFxbjBVyi0pg7') or one(c.get('fldH8umxRFCfP6Iio')) in ('In Transit', 'Delivered'):
        continue
    maru, xf = d(c.get('fldHnMdIBYDEdxBX0')), d(c.get('fldODhCKQl5k1d4I8'))
    plan = maru or xf
    # Booked = ready, not late (Maggie, November 30, 2026): a PO with an EFL Booking # goes by its Booking Cut-off.
    booking, cutoff, sailing = (c.get('fldQFYyEfiQLxhvFm') or '').strip(), d(c.get('fldSm2rRsksJ8daKe')), d(c.get('fldM2HUdnYxtsObWF'))
    if booking and (cutoff or sailing):
        plan = cutoff or sailing
    if not plan or plan > SUN:
        continue
    comp = one(c.get('fldsB9ttH3VmAJ8ig')).replace(' de ancho', '')
    items = [s.strip() for s in comp.split('|') if s.strip()]
    items = [s[0].upper() + s[1:].lower() if s.lower().startswith('doble costura') else s[0].upper() + s[1:] for s in items]
    rows.append(dict(
        po=c.get('fldaW3eA1EiCnWzwq') or '', of=(c.get('fld1yOntZ6nlM6Dv8') or '').strip(),
        programa=one(c.get('fldNFSSOYaWiGZdCQ')) or one(c.get('fldNEwm0LAC6ntnFf')),
        temporada=c.get('fldpdIj32J5qPZbZT') or '', estilo=c.get('fldOmgxSUkAvWsSjl') or '',
        color=one(c.get('fldS2kAkKZtZwOLfy')), cantidad=c.get('fldTh1u7viIjuIP2M') or 0,
        cortado=c.get('fldtBonLC7PnNXVNS'),
        fecha_plan=plan.isoformat(), fuente='Booking' if booking and (cutoff or sailing) else ('Maru' if maru else 'Ex-factory'),
        fecha_maru=maru.isoformat() if maru else '', booking=booking,
        booking_cutoff=cutoff.isoformat() if cutoff else '', sailing=sailing.isoformat() if sailing else '',
        ex_factory=xf.isoformat() if xf else '',
        dias_embarcar=(xf - today).days if xf else None,
        start_dc=c.get('fldoqvCqeYOq5VTT8') or '', end_dc=c.get('fldD8co79Vsnh4W2d') or '',
        semana='atrasadas' if plan < MON else MON.isoformat(),
        cps=one(c.get('fldcPhYah75C4ZK5z')), bodega=c.get('fldjF68L6yTefCfTo') or '',
        empaque=one(c.get('fldTd7d18LxkNhZsA')),
        precio_reg=c.get('fldLOezSOgEGHFiAt'), precio_bt=c.get('fldujXkQZ3rTpnkMW'),
        class_code=one(c.get('fldF2tIyK5AIJASfN')), hilo=one(c.get('flddo9WdbVdgCPyze')),
        patron=one(c.get('fldKAUSZOspkDi49t')), llave=one(c.get('fld4Lny4PyEU6sSHt')),
        complejidad=' | '.join(items)))

rows.sort(key=lambda p: (p['semana'] != 'atrasadas', p['cps'] or '~', p['of'] or '~', p['po']))
wk = f"{MON.isocalendar()[0]}-W{MON.isocalendar()[1]:02d} · Semana del {MON.day} de {MES[MON.month-1]} al {SUN.day} de {MES[SUN.month-1]}"
for p in rows:
    p['semana_txt'] = 'Atrasadas (fecha de plan antes de esta semana, sin embarcar)' if p['semana'] == 'atrasadas' else wk
json.dump(rows, open(out, 'w'), ensure_ascii=False)
print(f"{len(rows)} PO rows, {len(set(p['of'] or p['po'] for p in rows))} cards -> {out}")
