# Edge and Node Constraints

## *Edge Constraints*

* **Block occupancy** : A block is usually exclusive, so only one train should occupy it at a time.
* **Travel time** : Different train types take different time to cross the same edge because of speed differences.
* **Headway** : A minimum time gap must exist between consecutive trains using the same edge.
* **Directionality** : Some edges are single-directional, while others can support movement in both directions depending on the line type.
* **Length and fit** : A train must physically fit within the usable edge segment, especially for loops, sidings, or short sections.
* **Route Continuity Constraint** : A train must follow a connected sequence of edges.

## *Node Constraints*

* **Platform capacity** : A station platform can only host a limited number of trains at once, usually one in a basic model.
* **Dwell time** :  Trains spend different amounts of time at stations depending on type and passenger load.
* **Switching / routing** :  At junctions or crossover points, a train can only take routes allowed by the switch state.
* **Conflict at junctions** : Two trains cannot simultaneously claim the same junction movement if that creates a routing conflict.
* **Yard usage** :  Yards act as holding or staging nodes, not regular through-movement points, and are useful for delays or rescheduling.

