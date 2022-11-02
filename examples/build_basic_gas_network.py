from mes.domain import gas

# Connect a gas load and source together
load = gas.GasLoad()
source = gas.GasSource()
connection = load.connect_to(source)

# Connect a gos load and source via a pipe
load = gas.GasLoad()
source = gas.GasSource()
pipe = gas.GasLine()
connection1 = load.connect_to(pipe)
connection2 = source.connect_to(pipe)

# Trying to connect two sources or two loads will throw an error. Same with connecting two sources.
gas.GasLoad().connect_to(gas.GasLoad())
