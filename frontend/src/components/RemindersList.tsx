"use client";

import React from "react";
import RemindersQueue from "./RemindersQueue";

export default function RemindersList({ tenantId }: { tenantId?: string }) {
  return <RemindersQueue tenantId={tenantId} />;
}
