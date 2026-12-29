def test_health(client):
    r = client.get("/health")
    assert (r.status_code, r.json()) == (200, {"status": "ok"})


def test_tiendas(client):
    r = client.get("/api/tiendas")
    assert r.status_code == 200
    assert r.json()[0] == {"id": 1, "nombre": "Lima Centro", "ciudad": "Lima", "tipo": "FISICA"}
    assert len(r.json()) == 2


def test_productos(client):
    productos = client.get("/api/productos").json()
    assert [p["id"] for p in productos] == [1, 2, 18, 19, 28, 36]
    assert productos[0] == {"id": 1, "sku": "SKU-0001", "nombre": "Nimbus 14", "categoria": "Laptops",
                            "precio_lista": 1650.0, "vigente": False}
    assert productos[1]["vigente"] is True


def test_productos_por_categoria(client):
    assert [p["id"] for p in client.get("/api/productos?categoria=Laptops").json()] == [1, 2]
    assert client.get("/api/productos?categoria=Nada").json() == []
    assert len(client.get("/api/productos?categoria=").json()) == 6


def test_categorias(client):
    assert client.get("/api/categorias").json() == ["Accesorios", "Audio", "Gaming", "Laptops"]


def test_errores_en_formato_rfc_9457(client):
    for respuesta, estado, codigo in (
        (client.get("/api/no-existe"), 404, "RUTA_NO_ENCONTRADA"),
        (client.delete("/api/tiendas"), 405, "METODO_NO_PERMITIDO"),
        (client.get("/api/entrenamientos?limite=0"), 422, "DATOS_INVALIDOS"),
    ):
        assert respuesta.status_code == estado
        assert respuesta.headers["content-type"] == "application/problem+json"
        cuerpo = respuesta.json()
        assert cuerpo["code"] == codigo and cuerpo["status"] == estado
        assert {"type", "title", "detail"} <= cuerpo.keys()


def test_cors(client):
    r = client.get("/health", headers={"Origin": "http://localhost:5170"})
    assert r.headers["access-control-allow-origin"] == "http://localhost:5170"
    otro = client.get("/health", headers={"Origin": "http://ejemplo.test"})
    assert "access-control-allow-origin" not in otro.headers


def test_filtro_con_caracter_nulo_da_422(client):
    # PostgreSQL rechaza el byte nulo: antes daba 500 y cortaba la conexión.
    for ruta in ("/api/productos?categoria=%00", "/api/pronosticos/resumen?categoria=a%00b"):
        r = client.get(ruta)
        assert r.status_code == 422 and r.json()["code"] == "DATOS_INVALIDOS"
