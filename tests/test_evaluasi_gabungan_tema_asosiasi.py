import unittest

from scripts.evaluasi_gabungan_tema_asosiasi import expand_query


class FakeRelations:
    def __init__(self, results):
        self.results = results
        self.seen = []

    def similar_terms(self, source, limit=8, min_similarity=0.08):
        self.seen.append(source)
        return self.results.get(source, [])


def candidate(term, similarity=0.2, direct=0, contexts=0, context_similarity=0.0,
              conversations=0):
    return {
        "term": term,
        "similarity": similarity,
        "support_utterances": direct,
        "support_conversations": conversations,
        "shared_context_count": contexts,
        "context_similarity": context_similarity,
    }


class CombinedThemeAssociationExperimentTests(unittest.TestCase):
    def test_menambahkan_kandidat_dengan_bukti_ujaran_berulang(self):
        relations = FakeRelations({
            "musik": [candidate("berisik", direct=2, similarity=0.3)],
        })
        expanded, additions = expand_query("Musik tetangga", relations)
        self.assertEqual(additions, ["berisik"])
        self.assertIn("Musik tetangga", expanded)

    def test_menambahkan_kandidat_dengan_dua_konteks_lokal(self):
        relations = FakeRelations({
            "ujian": [
                candidate("cemas", direct=0, contexts=2, context_similarity=0.12)
            ],
        })
        _, additions = expand_query("takut ujian", relations)
        self.assertEqual(additions, ["cemas"])

    def test_menolak_kandidat_tanpa_bukti_yang_cukup(self):
        relations = FakeRelations({
            "musik": [
                candidate("berisik", direct=1, contexts=1, context_similarity=0.2)
            ],
        })
        expanded, additions = expand_query("musik", relations)
        self.assertEqual(additions, [])
        self.assertEqual(expanded, "musik")

    def test_membatasi_jumlah_kandidat_dan_menghindari_duplikasi(self):
        relations = FakeRelations({
            "musik": [
                candidate("berisik", direct=3, similarity=0.4),
                candidate("keras", direct=2, similarity=0.3),
                candidate("bising", direct=2, similarity=0.2),
                candidate("musik", direct=5, similarity=0.9),
            ],
        })
        _, additions = expand_query("musik", relations, max_terms=2)
        self.assertEqual(additions, ["berisik", "keras"])
        self.assertEqual(len(additions), 2)


if __name__ == "__main__":
    unittest.main()
