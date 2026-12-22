# TraceOffset

A request arrives six milliseconds before it leaves. Which clock is off,
and can the on-call engineer still identify a slow network hop?

TraceOffset uses one-way message timestamps and trusted transit bounds to
infer **ranges** of clock corrections. Runs offline with Python 3.10+.

    python3 traceoffset.py incident.json
        python3 traceoffset.py incident.json --threshold 38
            python3 -m unittest -v

            In the sample, add 8–10 ms to search timestamps and subtract 1–5 ms from
            index timestamps relative to the gateway. The query took 36–40 ms. It
            definitely crossed 20 ms; crossing 38 ms remains uncertain.

            ## Input contract

            See [incident.json](incident.json). Each message is an ordered array:

                [unique_id, source, target, sent_ms, received_ms, min_delay_ms, max_delay_ms]

                Use integer milliseconds and nonnegative ordered delay bounds. Pick one
                observed host as the reference. Use independent calibration or physical
                bounds; setting a tight upper bound from an SLA can exclude actual outages.
                The model assumes constant offsets over a short capture with matched events.
                Split captures at clock jumps. No clock settings are changed.

                ## How it works

                For observed difference D and corrections x, the delay equals
                D + x[target] - x[source]. Each interval yields two directed inequalities.
                Floyd–Warshall computes tight pairwise bounds in O(H³) time and O(H²)
                matrix space for H hosts. Pairwise differences preserve correlations that
                would be lost by subtracting independent host ranges.

                A negative cycle means no joint correction exists. The solver removes
                redundant messages until every remaining member is necessary for that
                conflict. This can require one additional solve per message. Other conflicts
                may exist; the returned set neither identifies a culprit nor guarantees
                minimum cardinality. Try adding this row to the sample to conflict with probe:

                    ["bad", "gateway", "search", 0, 0, 0, 0]

                    ## Output and limits

                    - Exit 0 means consistent. Add correction_ms to local timestamps. Null means
                      no path to the reference; local delay bounds remain usable.
                      - Links are ranked by guaranteed minimum delay. Slow means the entire
                        interval meets or exceeds the threshold. Normal means entirely below.
                          Uncertain means both outcomes are possible. Default threshold is 20 ms.
                          - Exit 1 reports a conflict. Exit 2 indicates an input or usage error.
                          - Maximum 40 hosts and 200 messages. Analyze one capture at a time.
                            Transit intervals alone cannot establish the cause of a service slowdown.
                            
