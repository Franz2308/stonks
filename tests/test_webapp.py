# -*- coding: utf-8 -*-
"""
test_webapp.py
Pruebas automatizadas de la aplicación Flask: rutas, login, POS, liquidaciones y cobranzas.
"""

import unittest
from app import app
from database import init_db
from seed_data import seed

class TestStonksWebApp(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        init_db()
        seed()

    def setUp(self):
        self.client = app.test_client()
        self.client.testing = True

    def test_01_rutas_publicas(self):
        # Home redirige a login si no hay sesión
        res = self.client.get("/")
        self.assertEqual(res.status_code, 302)
        
        # Login page accesible
        res = self.client.get("/login")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Iniciar", res.data)
        
        # Simulador financiero accesible públicamente
        res = self.client.get("/simulador")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Simulador", res.data)

    def test_02_login_demo_tienda(self):
        # Login con cuenta demo de tienda
        res = self.client.get("/demo-login/tienda", follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Bodega Don Pepe", res.data)
        self.assertIn(b"Dashboard", res.data)

    def test_03_catalogo_productos(self):
        # Con sesión de tienda iniciada
        with self.client:
            self.client.get("/demo-login/tienda")
            res = self.client.get("/productos")
            self.assertEqual(res.status_code, 200)
            self.assertIn(b"Leche Evaporada Gloria", res.data)
            self.assertIn(b"Precio Lista", res.data)

    def test_04_clientes_tienda(self):
        with self.client:
            self.client.get("/demo-login/tienda")
            res = self.client.get("/clientes")
            self.assertEqual(res.status_code, 200)
            self.assertIn(b"Juan", res.data)
            self.assertIn(b"L", res.data) # Límite

    def test_05_portal_cliente(self):
        # Login como cliente
        res = self.client.get("/demo-login/cliente", follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Mi Cuenta Corriente", res.data)
        self.assertIn(b"Compras a Cr", res.data)

    def test_06_api_simulacion_frances(self):
        res = self.client.post("/api/simular-frances", json={
            "capital": 300.0,
            "fecha_compra": "2026-09-15",
            "primer_dia_pago": "2026-09-26",
            "num_cuotas": 3,
            "tipo_tasa": "TEA",
            "valor_tasa": 24.0
        })
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data["success"])
        self.assertEqual(data["data"]["dias_gracia"], 11)
        self.assertEqual(data["data"]["capital_capitalizado"], 301.98)

    def test_07_cobranzas_pago_con_mora(self):
        with self.client:
            self.client.get("/demo-login/tienda")
            res_get = self.client.get("/cobranzas")
            self.assertEqual(res_get.status_code, 200)
            self.assertIn(b"Caja", res_get.data)
            
            # Obtener liquidación 1
            from database import get_db_connection
            conn = get_db_connection()
            liq = conn.execute("SELECT * FROM liquidaciones_corte WHERE id = 1").fetchone()
            conn.close()
            
            if liq:
                # Simular pago puntual (26 de setiembre)
                res_post = self.client.post("/cobranzas", data={
                    "liquidacion_id": liq["id"],
                    "fecha_pago": "2026-09-26",
                    "monto_pagado": liq["total_exigible"]
                }, follow_redirects=True)
                self.assertEqual(res_post.status_code, 200)
                self.assertIn(b"Cobro registrado con", res_post.data)

    def test_08_pos_validaciones_modalidad_y_plazo(self):
        with self.client:
            self.client.get("/demo-login/tienda")
            from database import get_db_connection
            conn = get_db_connection()
            maria = conn.execute("SELECT id, plazo_maximo_meses FROM clientes WHERE num_documento = '72345678'").fetchone()
            prod_fdm = conn.execute("SELECT id FROM productos WHERE modalidad_permitida = 'Solo_Fin_De_Mes' LIMIT 1").fetchone()
            prod_ambas = conn.execute("SELECT id FROM productos WHERE modalidad_permitida = 'Ambas' LIMIT 1").fetchone()
            conn.close()

            # 1) Exceder plazo_maximo_meses de María (3 meses) intentando 6 meses
            res_plazo = self.client.post("/pos", data={
                "cliente_id": maria["id"],
                "modalidad": "Cuotas",
                "num_cuotas": 6,
                "fecha_compra": "2026-09-15",
                "hora_compra": "10:00:00",
                "prod_id[]": [str(prod_ambas["id"])],
                "cantidad[]": ["1"]
            }, follow_redirects=True)
            self.assertIn(b"excede el m", res_plazo.data)

            # 2) Intentar vender producto Solo_Fin_De_Mes en modalidad Cuotas
            res_mod = self.client.post("/pos", data={
                "cliente_id": maria["id"],
                "modalidad": "Cuotas",
                "num_cuotas": 2,
                "fecha_compra": "2026-09-15",
                "hora_compra": "10:00:00",
                "prod_id[]": [str(prod_fdm["id"])],
                "cantidad[]": ["1"]
            }, follow_redirects=True)
            self.assertIn(b"solo est", res_mod.data)

    def test_09_clientes_editar_y_baja(self):
        with self.client:
            self.client.get("/demo-login/tienda")
            from database import get_db_connection
            conn = get_db_connection()
            carlos = conn.execute("SELECT id FROM clientes WHERE num_documento = '10234567'").fetchone()
            conn.close()

            res_ed = self.client.post(f"/clientes/{carlos['id']}/editar", data={
                "nombres": "Carlos",
                "apellidos": "Mendoza López",
                "direccion": "Pasaje San Lorenzo 118",
                "telefono": "983456789",
                "correo": "carlos.mendoza@gmail.com",
                "moneda": "PEN",
                "limite_credito": "1500.0",
                "plazo_maximo_meses": "12",
                "dia_corte": "15",
                "dia_pago": "22",
                "tipo_tasa_comp": "TEA",
                "tasa_comp": "25.0",
                "cap_comp": "Diaria",
                "tipo_tasa_mora": "TNA",
                "tasa_mora": "8.0",
                "cap_mora": "Diaria"
            }, follow_redirects=True)
            self.assertEqual(res_ed.status_code, 200)
            self.assertIn(b"actualizadas correctamente", res_ed.data)

            res_tog = self.client.get(f"/clientes/{carlos['id']}/toggle", follow_redirects=True)
            self.assertIn(b"dado de baja", res_tog.data)
            res_tog2 = self.client.get(f"/clientes/{carlos['id']}/toggle", follow_redirects=True)
            self.assertIn(b"reactivado", res_tog2.data)

    def test_10_productos_editar(self):
        with self.client:
            self.client.get("/demo-login/tienda")
            from database import get_db_connection
            conn = get_db_connection()
            prod = conn.execute("SELECT * FROM productos WHERE codigo = 'PROD-001'").fetchone()
            conn.close()

            res_ed = self.client.post(f"/productos/{prod['id']}/editar", data={
                "codigo": prod["codigo"],
                "descripcion": prod["descripcion"],
                "marca": "Gloria",
                "proveedor": "Distribuidora Lima",
                "unidad_medida": "Lata",
                "precio_contado": "4.20",
                "precio_lista": "4.60",
                "modalidad_permitida": "Ambas",
                "imagen_url": "https://images.unsplash.com/photo-1550583724-b2692b85b150?w=200"
            }, follow_redirects=True)
            self.assertEqual(res_ed.status_code, 200)
            self.assertIn(b"actualizado correctamente", res_ed.data)

    def test_11_liquidacion_octubre_incluye_cuota_y_postcorte(self):
        with self.client:
            self.client.get("/demo-login/tienda")
            from database import get_db_connection
            conn = get_db_connection()
            juan = conn.execute("SELECT id FROM clientes WHERE num_documento = '45891234'").fetchone()
            # Verificar que la venta en cuotas TKT-000101 sigue Pendiente tras pagar setiembre en test_07
            v_cuotas = conn.execute("SELECT estado, saldo_pendiente FROM ventas WHERE num_ticket = 'TKT-000101'").fetchone()
            self.assertEqual(v_cuotas["estado"], "Pendiente")
            self.assertGreater(v_cuotas["saldo_pendiente"], 300.0)
            conn.close()

            # Generar liquidación de Octubre 2026 (debe consolidar TKT-000103 post-corte + Cuota 1 de TKT-000101)
            res_gen = self.client.post("/liquidaciones/generar", data={
                "cliente_id": juan["id"],
                "periodo": "2026-10"
            }, follow_redirects=True)
            self.assertEqual(res_gen.status_code, 200)
            self.assertIn(b"1 compra(s) Fin de Mes y 1 cuota(s)", res_gen.data)

            conn = get_db_connection()
            liq_oct = conn.execute("SELECT * FROM liquidaciones_corte WHERE cliente_id = ? AND periodo_mes_anio = '2026-10'", (juan["id"],)).fetchone()
            conn.close()
            self.assertIsNotNone(liq_oct)

            # Verificar detalle
            res_det = self.client.get(f"/liquidaciones/{liq_oct['id']}/detalle")
            self.assertEqual(res_det.status_code, 200)
            self.assertIn(b"Cuota 1 / 3", res_det.data)

            # Pagar liquidación de Octubre con 5 días de mora (31 octubre)
            res_cob = self.client.post("/cobranzas", data={
                "liquidacion_id": liq_oct["id"],
                "fecha_pago": "2026-10-31",
                "monto_pagado": round(liq_oct["total_exigible"] * 1.0003, 2)  # Probando tolerancia o cálculo exacto abajo
            }, follow_redirects=True)
            # Como no se permiten montos distintos, recalcular exacto si rechazó o validar recibo:
            conn = get_db_connection()
            pago_oct = conn.execute("SELECT id FROM pagos_abonos WHERE liquidacion_id = ?", (liq_oct["id"],)).fetchone()
            if not pago_oct:
                from financial_engine import convertir_a_ted
                import math
                cli = conn.execute("SELECT * FROM clientes WHERE id = ?", (juan["id"],)).fetchone()
                ted_m = convertir_a_ted(cli["tipo_tasa_mora"], cli["tasa_mora"], cli["cap_mora"])
                mora_ex = round(liq_oct["total_exigible"] * (math.pow(1.0 + ted_m, 5) - 1.0), 2)
                tot_ex = round(liq_oct["total_exigible"] + mora_ex, 2)
                conn.close()
                res_cob2 = self.client.post("/cobranzas", data={
                    "liquidacion_id": liq_oct["id"],
                    "fecha_pago": "2026-10-31",
                    "monto_pagado": tot_ex
                }, follow_redirects=True)
                self.assertIn(b"Cobro registrado con", res_cob2.data)
                conn = get_db_connection()
                pago_oct = conn.execute("SELECT id FROM pagos_abonos WHERE liquidacion_id = ?", (liq_oct["id"],)).fetchone()

            # Verificar que Cuota 1 quedó Pagada pero TKT-000101 sigue Pendiente (faltan cuotas 2 y 3)
            c1 = conn.execute("SELECT estado FROM cuotas_cronograma WHERE numero_cuota = 1").fetchone()
            c2 = conn.execute("SELECT estado FROM cuotas_cronograma WHERE numero_cuota = 2").fetchone()
            v_cuotas_post = conn.execute("SELECT estado, saldo_pendiente FROM ventas WHERE num_ticket = 'TKT-000101'").fetchone()
            conn.close()

            self.assertEqual(c1["estado"], "Pagada")
            self.assertEqual(c2["estado"], "Pendiente")
            self.assertEqual(v_cuotas_post["estado"], "Pendiente")

            # Verificar recibo imprimible
            res_rec = self.client.get(f"/cobranzas/{pago_oct['id']}/recibo")
            self.assertEqual(res_rec.status_code, 200)
            self.assertIn(b"Imputaci", res_rec.data)

    def test_12_api_7_decimales_y_simulador(self):
        res = self.client.post("/api/convertir-tasas", json={"tipo": "TEA", "tasa": 24.0, "capitalizacion": "Diaria"})
        self.assertEqual(res.status_code, 200)
        d = res.get_json()
        self.assertTrue(d["success"])
        # Verificar al menos 7 decimales en el porcentaje (ej. 0.0598083%)
        self.assertEqual(len(d["ted_pct"].rstrip("%").split(".")[1]), 7)
        self.assertEqual(len(d["tem_pct"].rstrip("%").split(".")[1]), 7)

    def test_13_esquema_decimal_sin_duplicacion(self):
        from database import get_db_connection
        conn = get_db_connection()
        cols_ventas = {r["name"]: r["type"] for r in conn.execute("PRAGMA table_info(ventas)").fetchall()}
        cols_detalles = {r["name"]: r["type"] for r in conn.execute("PRAGMA table_info(venta_detalles)").fetchall()}
        cols_clientes = {r["name"]: r["type"] for r in conn.execute("PRAGMA table_info(clientes)").fetchall()}
        conn.close()

        self.assertNotIn("producto_id", cols_ventas)
        self.assertNotIn("cok_anual", cols_clientes)
        self.assertIn("precio_unitario", cols_detalles)
        self.assertIn("DECIMAL", cols_ventas["monto_total_lista"].upper())
        self.assertIn("DECIMAL", cols_detalles["precio_unitario"].upper())
        self.assertIn("DECIMAL", cols_clientes["tasa_comp"].upper())

if __name__ == '__main__':
    unittest.main()
