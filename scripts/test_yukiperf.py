import csv
import gzip
import json
import tempfile
import unittest
from pathlib import Path

import yukiperf


class PerfAnalysisTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.out = self.folder / "output"

    def write(self, r, report_id, dimension, ms):
        chunk = dict(dimension=dimension, chunkX=-2, chunkZ=2, metric=dict(mspt=ms, max=4, samples=10))
        report = dict(reportId=report_id, generatedAtEpochMillis=r, sampling={"droppedSamples": 2},
                      chunks=[chunk], tickables=[], owners=[], loaderSources=[])
        index = dict(tickCount=100, nanosPerSample=1000000,
                     entries=[dict(x=-25, z=37, samples=20, measurementStartTick=51, dimension=dimension)])
        data = dict(schema=1, round=r, rounds=3, requestedSeconds=5, history=[{"endMillis": 100}],
                    sourceVersion="fixture", snapshot=dict(report=report, hotspots=index))
        with gzip.open(self.folder / f"round-{r}.json.gz", "wt") as f:
            json.dump(data, f)

    def test_separate_dimensions_and_missing_rounds(self):
        self.write(1, 11, "minecraft:overworld", 1)
        self.write(2, 12, "minecraft:the_end", 9)
        self.write(3, 13, "minecraft:overworld", 3)
        rows = yukiperf.analyze(self.folder, self.out)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["observedRounds"], [1, 3])
        self.assertEqual(rows[0]["meanWhenListed"], 2)
        self.assertEqual(rows[0]["blockX"], -24)
        with (self.out / "hotspots.csv").open(encoding="utf-8-sig") as f:
            row = next(csv.DictReader(f))
            self.assertEqual(row["chunkX"], "-2")
            self.assertAlmostEqual(float(row["estimatedMspt"]), 0.4)
        with (self.out / "history.csv").open(encoding="utf-8-sig") as f:
            self.assertEqual(len(list(csv.DictReader(f))), 1)

    def test_repeated_report(self):
        self.write(1, 11, "minecraft:overworld", 1)
        self.write(2, 11, "minecraft:overworld", 2)
        with self.assertRaises(ValueError):
            yukiperf.analyze(self.folder, self.out)


if __name__ == "__main__":
    unittest.main()
