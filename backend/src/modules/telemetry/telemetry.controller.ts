import { Request, Response } from 'express';
import prisma from '../../shared/db';

export const handleTelemetryRun = async (req: Request, res: Response) => {
    try {
        const runData = req.body;

        // Basic validation: Check if run_id exists
        if (!runData.run_id) {
            return res.status(400).json({ error: "Missing run_id" });
        }

        console.log(`Received telemetry for Run ID: ${runData.run_id}`);

        // Destructure to separate main run fields from relations
        // The engine sends keys matching the Python models, which match DB columns mostly.
        const {
            run_id,
            thread_id,
            start_time,
            end_time,
            status: rawStatus,
            total_tokens,
            metadata_info,
            traces,
            snapshots
        } = runData;

        // Normalize status to uppercase to match Prisma enum (SUCCESS, FAILED, CRASHED, RUNNING)
        const status = typeof rawStatus === 'string' ? rawStatus.toUpperCase() : rawStatus;

        // Create the Run with nested writes for Traces and Snapshots
        const result = await prisma.agent_runs.create({
            data: {
                run_id,
                thread_id,
                start_time, // Prisma accepts ISO strings
                end_time,
                status,     // Must match one of the enum values
                total_tokens,
                metadata_info,
                llm_traces: {
                    create: traces.map((t: any) => ({
                        trace_id: t.trace_id,
                        timestamp: t.timestamp,
                        node_name: t.node_name,
                        node_type: t.node_type,
                        subskill: t.subskill,
                        model: t.model,
                        latency_ms: t.latency_ms,
                        input_tokens: t.input_tokens,
                        output_tokens: t.output_tokens,
                        cached_tokens: t.cached_tokens,
                        checkpoint_id: t.checkpoint_id,
                        messages: t.messages,
                        response_data: t.response_data
                    }))
                },
                state_snapshots: {
                    create: snapshots.map((s: any) => ({
                        snapshot_id: s.snapshot_id,
                        timestamp: s.timestamp,
                        step_order: s.step_order,
                        state_data: s.state_data,
                        checkpoint_id: s.checkpoint_id
                    }))
                }
            }
        });

        console.log(`Successfully saved Run ${result.run_id} with ${traces?.length || 0} traces.`);
        res.status(201).json({ status: "success", run_id: result.run_id });

    } catch (error) {
        console.error("Error saving telemetry:", error);
        // Return details for debugging during dev (safe for internal tool)
        res.status(500).json({ error: "Failed to save run data", details: String(error) });
    }
};
