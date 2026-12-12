import cppyy
from ns import ns

cppyy.cppdef("""
#include "ns3/fatal-error.h"

void TestNs3Fatal()
{
    NS_FATAL_ERROR("Intentional ns-3 fatal error from Python");
}
""")

print("About to trigger ns-3 fatal error", flush=True)

cppyy.gbl.TestNs3Fatal()

print("This should never execute", flush=True)