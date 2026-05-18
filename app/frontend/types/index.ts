/** DocOS Type Definitions */

export type ElementType = 'text' | 'image' | 'table' | 'formula' | 'diagram' | 'shape' | 'handwriting' | 'stamp' | 'unknown';

export interface BBox {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
}

export interface StyleMetadata {
  font_family?: string;
  font_size?: number;
  font_weight?: string;
  font_style?: string;
  color?: string;
  background_color?: string;
  text_align?: string;
  line_height?: number;
  opacity?: number;
  rotation?: number;
}

export interface CorrectionRecord {
  timestamp: number;
  original_text: string;
  corrected_text: string;
  model_used: string;
  confidence_before: number;
  confidence_after: number;
}

export interface DocumentElement {
  id: string;
  type: ElementType;
  bbox: BBox;
  z_index: number;
  editable: boolean;
  visible: boolean;
  locked: boolean;
  confidence: number;
  text: string;
  corrected_text?: string;
  latex?: string;
  style: StyleMetadata;
  source_crop?: string;
  source_crop_base64?: string;
  table_data?: string[][];
  metadata: Record<string, any>;
  correction_history: CorrectionRecord[];
}

export interface PageScene {
  page_index: number;
  width: number;
  height: number;
  source_image: string;
  source_image_url?: string;
  elements: DocumentElement[];
  processed: boolean;
  processing_status: string;
  processing_progress: number;
  error_message?: string;
}

export interface DocumentSceneGraph {
  document_id: string;
  filename: string;
  total_pages: number;
  pages: PageScene[];
  created_at: number;
  updated_at: number;
  metadata: Record<string, any>;
}

export interface ProcessingStatus {
  status: string;
  progress: number;
  current_page: number;
  total_pages: number;
  error?: string;
}

export interface ExportFormat {
  id: string;
  label: string;
  icon: string;
  description: string;
}

export interface AiActionRequest {
  document_id: string;
  page_index: number;
  element_ids: string[];
  command: string;
  context?: Record<string, any>;
}

export interface HealthStatus {
  status: string;
  version: string;
  demo_mode: boolean;
  gemini_available: boolean;
  storage_root: string;
  gemini_keys_count: number;
}
