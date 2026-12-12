# FastBox Delivery System
# simulates one day of delivery operations for a logistics company

import math
import json
import sys
import random
import csv
import os


# reads json file and returns the parsed data
def read_json_file(file_path):
    with open(file_path, 'r') as file:
        content = file.read()
    return json.loads(content)


# calculates straight line distance between two points
def calculate_euclidean_distance(point1, point2):
    x1, y1 = point1
    x2, y2 = point2
    return math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)


# handles different json input formats and converts to standard format
def normalize_data(data):
    normalized = {
        'warehouses': {},
        'agents': {},
        'packages': []
    }

    # warehouses can be list of objects or dictionary
    if isinstance(data['warehouses'], list):
        for warehouse in data['warehouses']:
            normalized['warehouses'][warehouse['id']] = warehouse['location']
    else:
        normalized['warehouses'] = data['warehouses'].copy()

    # agents can be list of objects or dictionary
    if isinstance(data['agents'], list):
        for agent in data['agents']:
            normalized['agents'][agent['id']] = agent['location']
    else:
        normalized['agents'] = data['agents'].copy()

    # packages - check for warehouse_id or warehouse key
    for package in data['packages']:
        warehouse_key = 'warehouse_id' if 'warehouse_id' in package else 'warehouse'
        normalized['packages'].append({
            'id': package['id'],
            'warehouse': package[warehouse_key],
            'destination': package['destination']
        })

    return normalized


# assigns each package to the closest agent based on agent-to-warehouse distance
def assign_packages_to_agents(data):
    warehouses = data['warehouses']
    agents = data['agents']
    packages = data['packages']

    if not agents:
        raise ValueError('The input needs at least one agent')

    # initialize empty assignment list for each agent
    assignments = {agent_id: [] for agent_id in agents}

    # go through each package and find nearest agent
    for package in packages:
        warehouse_loc = warehouses[package['warehouse']]

        nearest_agent = None
        min_dist = float('inf')

        for agent_id, agent_loc in agents.items():
            dist = calculate_euclidean_distance(agent_loc, warehouse_loc)
            if dist < min_dist:
                min_dist = dist
                nearest_agent = agent_id

        # assign this package to the nearest agent
        assignments[nearest_agent].append(package)

    return assignments


# generates a random delay between 0 and 10 minutes
def get_random_delay():
    return round(random.uniform(0, 10), 2)


# runs the delivery simulation and calculates distances for each agent
def simulate_deliveries(data, assignments, enable_delays=False):
    warehouses = data['warehouses']
    agents = data['agents']
    results = {}
    delivery_logs = []

    for agent_id, agent_start in agents.items():
        packages_list = assignments[agent_id]
        total_distance = 0.0
        total_delay = 0.0
        current_pos = list(agent_start)
        routes = []

        # process each package assigned to this agent
        for package in packages_list:
            warehouse_loc = warehouses[package['warehouse']]
            dest = package['destination']

            # distance from current position to warehouse
            dist_to_warehouse = calculate_euclidean_distance(current_pos, warehouse_loc)
            total_distance += dist_to_warehouse

            # distance from warehouse to destination
            dist_to_dest = calculate_euclidean_distance(warehouse_loc, dest)
            total_distance += dist_to_dest

            # add random delay if enabled
            delay = get_random_delay() if enable_delays else 0
            total_delay += delay

            # store route info for visualization
            routes.append({
                'package': package['id'],
                'from': current_pos,
                'warehouse': warehouse_loc,
                'to': dest,
                'delay': delay
            })

            # log the delivery
            delivery_logs.append({
                'agent': agent_id,
                'package': package['id'],
                'warehouse': package['warehouse'],
                'distance': round(dist_to_warehouse + dist_to_dest, 2),
                'delay': delay
            })

            # update agent position to destination
            current_pos = list(dest)

        # calculate efficiency (average distance per package)
        num_delivered = len(packages_list)
        if num_delivered > 0:
            efficiency = total_distance / num_delivered
        else:
            efficiency = 0.0

        results[agent_id] = {
            'packages_delivered': num_delivered,
            'total_distance': round(total_distance, 2),
            'efficiency': round(efficiency, 2),
            'total_delay': round(total_delay, 2),
            'routes': routes
        }

    return results, delivery_logs


# finds the best agent (lowest efficiency = least distance per package)
def find_best_agent(results):
    best_agent = None
    best_efficiency = float('inf')

    # sort to get consistent results
    for agent_id in sorted(results.keys()):
        stats = results[agent_id]
        # only consider agents who actually delivered something
        if stats['packages_delivered'] > 0:
            if stats['efficiency'] < best_efficiency:
                best_efficiency = stats['efficiency']
                best_agent = agent_id

    return best_agent


# creates the report dictionary in the required format
def generate_report(results, best_agent):
    report = {}

    # add stats for each agent (without routes - keep report clean)
    for agent_id in sorted(results.keys()):
        report[agent_id] = {
            'packages_delivered': results[agent_id]['packages_delivered'],
            'total_distance': results[agent_id]['total_distance'],
            'efficiency': results[agent_id]['efficiency']
        }

    report['best_agent'] = best_agent
    return report


# saves the report to a json file
def save_report(report, file_path):
    with open(file_path, 'w') as file:
        json.dump(report, file, indent=4)


# draws an ascii grid showing warehouses, agents and destinations
def draw_ascii_routes(results, data):
    print("\n" + "=" * 50)
    print("ASCII ROUTE VISUALIZATION")
    print("=" * 50)

    # collect all points to find grid size
    all_points = []
    for loc in data['warehouses'].values():
        all_points.append(loc)
    for loc in data['agents'].values():
        all_points.append(loc)
    for pkg in data['packages']:
        all_points.append(pkg['destination'])

    if not all_points:
        return

    max_x = max(p[0] for p in all_points)
    max_y = max(p[1] for p in all_points)

    # scale to fit in terminal (40 wide, 20 tall max)
    scale_x = max(1, (max_x + 1) // 40 + 1)
    scale_y = max(1, (max_y + 1) // 20 + 1)

    grid_w = min(40, (max_x // scale_x) + 2)
    grid_h = min(20, (max_y // scale_y) + 2)

    # create empty grid with dots
    grid = [['.' for _ in range(grid_w)] for _ in range(grid_h)]

    # place warehouses (W)
    for w_id, loc in data['warehouses'].items():
        x = min(loc[0] // scale_x, grid_w - 1)
        y = min(loc[1] // scale_y, grid_h - 1)
        grid[y][x] = 'W'

    # place agents (A)
    for a_id, loc in data['agents'].items():
        x = min(loc[0] // scale_x, grid_w - 1)
        y = min(loc[1] // scale_y, grid_h - 1)
        grid[y][x] = 'A'

    # place destinations (D)
    for pkg in data['packages']:
        dest = pkg['destination']
        x = min(dest[0] // scale_x, grid_w - 1)
        y = min(dest[1] // scale_y, grid_h - 1)
        if grid[y][x] == '.':
            grid[y][x] = 'D'

    # print the grid (y=0 at bottom)
    print("\nLegend: W=Warehouse, A=Agent, D=Destination")
    print("-" * (grid_w + 2))
    for row in reversed(grid):
        print("|" + "".join(row) + "|")
    print("-" * (grid_w + 2))

    # print route details
    for agent_id in sorted(results.keys()):
        routes = results[agent_id].get('routes', [])
        if routes:
            print(f"\n{agent_id} routes:")
            for r in routes:
                route_str = f"  {r['package']}: {r['from']} -> {r['warehouse']} -> {r['to']}"
                if r['delay'] > 0:
                    route_str += f" (delay: {r['delay']}min)"
                print(route_str)


# adds a new agent to the simulation (bonus feature)
def add_new_agent(data, agent_id, location):
    if agent_id in data['agents']:
        print(f"Agent {agent_id} already exists!")
        return False

    data['agents'][agent_id] = location
    print(f"[BONUS] New agent {agent_id} joined at position {location}")
    return True


# exports all agent stats to csv file with best agent marked
def export_to_csv(results, best_agent, file_path):
    with open(file_path, 'w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['agent_id', 'packages_delivered', 'total_distance', 'efficiency', 'is_best'])

        for agent_id in sorted(results.keys()):
            stats = results[agent_id]
            is_best = 'yes' if agent_id == best_agent else 'no'
            writer.writerow([
                agent_id,
                stats['packages_delivered'],
                stats['total_distance'],
                stats['efficiency'],
                is_best
            ])

    print(f"CSV exported to {file_path}")


# the csv report sits next to the json report; it never shares or replaces its path
def csv_path_for(output_file):
    csv_file = os.path.splitext(output_file)[0] + '.csv'
    if csv_file == output_file:
        csv_file += '.csv'
    return csv_file


# main simulation runner
def run_simulation(input_file, output_file='report.json', enable_delays=True,
                   show_ascii=True, add_random_agent=True):

    print(f"Reading data from {input_file}...")
    raw_data = read_json_file(input_file)
    data = normalize_data(raw_data)

    print(f"Found {len(data['warehouses'])} warehouses, {len(data['agents'])} agents, {len(data['packages'])} packages")

    # bonus: randomly add new agent mid-day
    if add_random_agent and random.random() > 0.5:
        new_x = random.randint(0, 100)
        new_y = random.randint(0, 100)
        new_id = f"A{len(data['agents']) + 1}"
        add_new_agent(data, new_id, [new_x, new_y])

    # assign packages to nearest agents
    print("\nAssigning packages to agents...")
    assignments = assign_packages_to_agents(data)

    for agent_id, pkgs in assignments.items():
        if pkgs:
            pkg_ids = [p['id'] for p in pkgs]
            print(f"  {agent_id}: {pkg_ids}")

    # run the simulation
    print("\nSimulating deliveries...")
    if enable_delays:
        print("(random delays enabled)")

    results, logs = simulate_deliveries(data, assignments, enable_delays)

    # find the most efficient agent
    best_agent = find_best_agent(results)

    # create and save report
    report = generate_report(results, best_agent)
    save_report(report, output_file)
    print(f"\nReport saved to {output_file}")

    # export to csv
    csv_file = csv_path_for(output_file)
    export_to_csv(results, best_agent, csv_file)

    # print summary
    print("\n" + "=" * 50)
    print("DELIVERY REPORT SUMMARY")
    print("=" * 50)

    total_pkgs = sum(r['packages_delivered'] for r in results.values())
    total_dist = sum(r['total_distance'] for r in results.values())
    total_delay = sum(r['total_delay'] for r in results.values())

    for agent_id in sorted(results.keys()):
        stats = results[agent_id]
        print(f"\n{agent_id}:")
        print(f"  Packages: {stats['packages_delivered']}")
        print(f"  Distance: {stats['total_distance']:.2f}")
        print(f"  Efficiency: {stats['efficiency']:.2f}")
        if enable_delays:
            print(f"  Delay: {stats['total_delay']:.2f} min")

    print(f"\n{'=' * 50}")
    print(f"Total Packages: {total_pkgs}")
    print(f"Total Distance: {total_dist:.2f}")
    if enable_delays:
        print(f"Total Delays: {total_delay:.2f} min")
    print(f"Best Agent: {best_agent}")
    print("=" * 50)

    # show ascii visualization
    if show_ascii:
        draw_ascii_routes(results, data)

    # verify all packages delivered
    expected = len(data['packages'])
    if total_pkgs == expected:
        print(f"\nAll {expected} packages delivered successfully!")
    else:
        print(f"\nWarning: Expected {expected} but delivered {total_pkgs}")

    return report


# entry point
def main():
    # get input file from command line or use default
    if len(sys.argv) < 2:
        input_file = 'data.json'
    else:
        input_file = sys.argv[1]

    # get output file from command line or use default
    if len(sys.argv) >= 3:
        output_file = sys.argv[2]
    else:
        output_file = 'report.json'

    try:
        run_simulation(input_file, output_file)
    except FileNotFoundError:
        print(f"Error: File '{input_file}' not found")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON - {e}")
        sys.exit(1)
    except KeyError as e:
        print(f"Error: Missing field - {e}")
        sys.exit(1)
    except ValueError as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
