import csv
import json
import os
import tempfile
import unittest

import delivery_system as ds

# W at the origin, agent A is 3-4-5 from it, and the package goes to (6, 8), 10 further on.
BASIC = {
    'warehouses': {'W': [0, 0]},
    'agents': {'A': [3, 4]},
    'packages': [{'id': 'P', 'warehouse': 'W', 'destination': [6, 8]}],
}


def run(data, output_name='report.json', **kwargs):
    folder = tempfile.mkdtemp()
    source = os.path.join(folder, 'in.json')
    with open(source, 'w') as handle:
        json.dump(data, handle)
    options = dict(enable_delays=False, show_ascii=False, add_random_agent=False)
    options.update(kwargs)
    output = os.path.join(folder, output_name)
    report = ds.run_simulation(source, output, **options)
    return folder, output, report


class NormalizeTests(unittest.TestCase):
    def test_lists_and_dicts_normalize_the_same_way(self):
        as_lists = {
            'warehouses': [{'id': 'W', 'location': [0, 0]}],
            'agents': [{'id': 'A', 'location': [3, 4]}],
            'packages': [{'id': 'P', 'warehouse_id': 'W', 'destination': [6, 8]}],
        }
        self.assertEqual(ds.normalize_data(as_lists), ds.normalize_data(BASIC))


class AssignmentTests(unittest.TestCase):
    def test_package_goes_to_the_agent_nearest_its_warehouse(self):
        data = ds.normalize_data({
            'warehouses': {'W': [0, 0]},
            'agents': {'far': [50, 50], 'near': [1, 1]},
            'packages': [{'id': 'P', 'warehouse': 'W', 'destination': [5, 5]}],
        })
        assignments = ds.assign_packages_to_agents(data)
        self.assertEqual([p['id'] for p in assignments['near']], ['P'])
        self.assertEqual(assignments['far'], [])

    def test_no_agents_is_a_clear_error(self):
        data = ds.normalize_data({**BASIC, 'agents': {}})
        with self.assertRaisesRegex(ValueError, 'at least one agent'):
            ds.assign_packages_to_agents(data)


class SimulationTests(unittest.TestCase):
    def test_distance_is_agent_to_warehouse_plus_warehouse_to_destination(self):
        _, _, report = run(BASIC)
        self.assertEqual(report['A'], {'packages_delivered': 1, 'total_distance': 15.0, 'efficiency': 15.0})
        self.assertEqual(report['best_agent'], 'A')

    def test_agent_position_moves_to_each_destination(self):
        data = ds.normalize_data({
            'warehouses': {'W': [0, 0]},
            'agents': {'A': [0, 0]},
            'packages': [
                {'id': 'P1', 'warehouse': 'W', 'destination': [3, 4]},
                {'id': 'P2', 'warehouse': 'W', 'destination': [0, 0]},
            ],
        })
        results, _ = ds.simulate_deliveries(data, ds.assign_packages_to_agents(data))
        # 0 + 5, then back from (3, 4) to the warehouse (5) and 0 on to the destination.
        self.assertEqual(results['A']['total_distance'], 10.0)

    def test_idle_agent_is_never_best(self):
        results = {
            'idle': {'packages_delivered': 0, 'efficiency': 0.0},
            'busy': {'packages_delivered': 2, 'efficiency': 9.0},
        }
        self.assertEqual(ds.find_best_agent(results), 'busy')
        self.assertIsNone(ds.find_best_agent({'idle': results['idle']}))

    def test_delays_are_zero_unless_enabled(self):
        data = ds.normalize_data(BASIC)
        results, _ = ds.simulate_deliveries(data, ds.assign_packages_to_agents(data))
        self.assertEqual(results['A']['total_delay'], 0.0)


class OutputPathTests(unittest.TestCase):
    def test_csv_sits_next_to_the_json_report(self):
        folder, output, _ = run(BASIC)
        self.assertEqual(sorted(os.listdir(folder)), ['in.json', 'report.csv', 'report.json'])
        with open(output) as handle:
            self.assertEqual(json.load(handle)['best_agent'], 'A')
        with open(os.path.join(folder, 'report.csv'), newline='') as handle:
            self.assertEqual(next(csv.reader(handle))[0], 'agent_id')

    def test_output_name_without_json_does_not_overwrite_the_report(self):
        folder, output, _ = run(BASIC, output_name='report')
        with open(output) as handle:
            self.assertEqual(json.load(handle)['best_agent'], 'A')
        self.assertTrue(os.path.exists(os.path.join(folder, 'report.csv')))

    def test_json_in_a_folder_name_is_left_alone(self):
        folder = tempfile.mkdtemp()
        nested = os.path.join(folder, 'runs.json.d')
        os.mkdir(nested)
        self.assertEqual(ds.csv_path_for(os.path.join(nested, 'r.json')), os.path.join(nested, 'r.csv'))

    def test_a_csv_output_name_never_collides_with_its_own_csv(self):
        self.assertNotEqual(ds.csv_path_for('report.csv'), 'report.csv')


if __name__ == '__main__':
    unittest.main()
