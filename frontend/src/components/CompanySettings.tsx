"use client";

import React from "react";
import SettingsPage from "@/app/settings/page";

interface CompanySettingsProps {
  isOpen?: boolean;
  onClose?: () => void;
}

export default function CompanySettings({ isOpen, onClose }: CompanySettingsProps) {
  if (isOpen === false) return null;
  return <SettingsPage />;
}
