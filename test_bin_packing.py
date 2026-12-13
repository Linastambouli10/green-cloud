import unittest

from bin_packing import VM, lower_bound, order_vms, pack, validate_placement


class PackingTests(unittest.TestCase):
    def test_empty_and_exact_fit(self):
        for vms, expected in [([], 0), ([VM(0, 100, 128)], 1)]:
            for algorithm in ("FFD", "BFD"):
                groups = pack(order_vms(vms, 100, 128), 100, 128, algorithm)
                self.assertEqual(len(groups), expected)
                validate_placement(vms, groups, 100, 128)
                self.assertEqual(lower_bound(vms, 100, 128), expected)

    def test_each_capacity_is_enforced(self):
        for cpu, ram in [(51, 10), (10, 65)]:
            vms = [VM(0, cpu, ram), VM(1, cpu, ram)]
            for algorithm in ("FFD", "BFD"):
                groups = pack(order_vms(vms, 100, 128), 100, 128, algorithm)
                self.assertEqual(len(groups), 2)
                validate_placement(vms, groups, 100, 128)

    def test_first_and_best_fit_make_different_choices(self):
        vms = [VM(0, 80, 10), VM(1, 60, 100), VM(2, 10, 10)]
        ordered = order_vms(vms, 100, 128)
        self.assertEqual([vm.id for vm in ordered], [0, 1, 2])
        first = pack(ordered, 100, 128, "FFD")
        best = pack(ordered, 100, 128, "BFD")
        self.assertEqual([vm.id for vm in first[0]], [0, 2])
        self.assertEqual([vm.id for vm in best[1]], [1, 2])
        for groups in (first, best):
            validate_placement(vms, groups, 100, 128)

    def test_order_and_bfd_ties_use_stable_rules(self):
        vms = [VM(2, 10, 10), VM(1, 61, 77), VM(0, 61, 77)]
        ordered = order_vms(vms, 100, 128)
        self.assertEqual([vm.id for vm in ordered], [0, 1, 2])
        self.assertEqual([vm.id for vm in pack(ordered, 100, 128, "BFD")[0]], [0, 2])

    def test_invalid_inputs_and_placements(self):
        for vms in ([VM(1, 101, 1)], [VM(1, 1, 129)], [VM(1, 0, 1)],
                    [VM(1, 1, 1), VM(1, 2, 2)]):
            with self.assertRaises(ValueError):
                order_vms(vms, 100, 128)
        with self.assertRaises(ValueError):
            validate_placement([VM(0, 1, 1)], [], 100, 128)
        with self.assertRaises(ValueError):
            vms = [VM(0, 60, 80), VM(1, 60, 80)]
            validate_placement(vms, [vms], 100, 128)


if __name__ == "__main__":
    unittest.main()
