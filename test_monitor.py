import datetime as dt, json, unittest
from pathlib import Path
from unittest import mock
import monitor as m

CFG = json.loads((Path(__file__).parent / "config.json").read_text(encoding="utf-8"))
T = CFG["teto_ida_e_volta"]
AGORA = dt.datetime.now(dt.timezone.utc)


class Titulos(unittest.TestCase):
    def test_internacionais(self):
        for titulo, regiao, preco in [
            ("Caribe BARATO! Voos diretos para Punta Cana ou Cancún a partir de R$ 1.306 ida e volta saindo de São Paulo!", "Caribe", 1306),
            ("Baixou! Passagens aéreas para Santiago a partir de R$ 968 ida e volta", "America do Sul", 968),
            ("Trecho para Santiago a partir de R$ 479 ou 36 mil pontos Azul + taxas", "America do Sul", 958),
            ("Passagens para Miami a partir de R$ 1.865 e voos diretos da Azul por R$ 2.912", "America do Norte", 1865),
            ("Voos de Belém para Lisboa a partir de R$ 2.900 ida e volta", "Europa", 2900),
            ("Voos diretos para São Paulo para Punta Cana a partir de R$ 1.850 ida e volta", "Caribe", 1850),
            ("Passagens para Chicago a partir de R$ 2.125 saindo do Rio e mais cidades", "America do Norte", 2125),
            ("África do Sul: voos diretos por R$ 3.252 saindo de SP ou conexão desde R$ 3.484 do Rio", "Africa", 3252),
        ]:
            r = m.analisar_titulo(titulo, T)
            self.assertEqual((r["regiao"], r["preco"]), (regiao, preco), titulo)

    def test_ignorados(self):
        for titulo in [
            "Viaje no Carnaval 2027! Voos para a semana de folia a partir de R$ 366 ida e volta",
            "Data dupla tem passagens nacionais a partir de R$ 293 ida e volta com Azul, Gol e Latam",
            "Pacotes para o Chile! Voos + hospedagem para Santiago a partir de R$ 1.620 por pessoa",
            "Voe de Fortaleza para Paris a partir de 89 mil milhas Smiles + taxas",
            "Passagens para Lisboa com R$ 300 OFF",
            "Voos diretos para Nova York por R$ 2.100 ida e volta saindo do Rio de Janeiro",
            "Voos de Lisboa para Salvador, Belém, Maceió, Recife, Natal e Fortaleza por apenas R$ 485",
            "Voe de Fortaleza para Paris a partir de R$ 2.900 ida e volta",
            "Disney de Paris comemora 35 anos em 2027",
        ]:
            self.assertIsNone(m.analisar_titulo(titulo, T), titulo)


class Api(unittest.TestCase):
    def ler(self, origem="SAO", **extra):
        base = {"origin_airport": "GRU", "departure_at": "2027-03-01T10:00:00-03:00", "return_at": "2027-03-10T10:00:00Z", "transfers": 1}
        dados = [{**base, "destination": d, "price": p} for d, p in [("LIS", 2500), ("REC", 300), ("MIA", 9000), ("ZZZ", 10)]]
        with mock.patch.object(m, "baixar", return_value=json.dumps({"success": True, "currency": "brl", "data": dados, **extra}).encode()):
            return m.ler_api(origem, "x", CFG, m.ler_json(m.AQUI / "locais.json", {}))

    def test_so_internacional_abaixo_do_teto(self):
        self.assertEqual([o["chave"] for o in self.ler()], ["destino:SAO:LIS"])

    def test_belem_separado(self):
        o = self.ler(origem="BEL")[0]
        self.assertEqual(o["chave"], "destino:BEL:LIS")
        self.assertTrue(o["titulo"].startswith("[Belém] "))

    def test_recusa_outra_moeda(self):
        with self.assertRaises(RuntimeError):
            self.ler(currency="rub")


class Repeticao(unittest.TestCase):
    def test_regras(self):
        v = {"destino:LIS": {"preco": 3000, "quando": AGORA.isoformat()}, "http://p": {"preco": 3000, "quando": AGORA.isoformat()}}
        n = lambda chave, preco, quando=AGORA: m.e_novidade({"chave": chave, "preco": preco}, v, CFG, quando)
        self.assertFalse(n("destino:LIS", 2900))
        self.assertTrue(n("destino:LIS", 2600))
        self.assertTrue(n("destino:LIS", 3000, AGORA + dt.timedelta(days=15)))
        self.assertFalse(n("http://p", 1000))
        self.assertTrue(n("destino:MIA", 2000))


if __name__ == "__main__":
    unittest.main()
