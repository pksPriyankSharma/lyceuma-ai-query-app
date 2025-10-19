import React, { useState, useEffect } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Progress } from '@/components/ui/progress';
import { Badge } from '@/components/ui/badge';
import { 
  Upload, 
  File, 
  FileText, 
  Image, 
  Video,
  Loader2,
  CheckCircle,
  XCircle,
  Trash2,
  CloudUpload,
  RefreshCw,
  Eye,
  Clock,
  AlertTriangle
} from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';

export const FileUpload = () => {
  const [selectedFiles, setSelectedFiles] = useState([]);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [uploadedFiles, setUploadedFiles] = useState([]);
  const [isLoadingFiles, setIsLoadingFiles] = useState(false);
  const { getAuthHeaders } = useAuth();

  // Fetch uploaded files on component mount
  useEffect(() => {
    fetchUploadedFiles();
    // Set up polling for real-time updates
    const interval = setInterval(fetchUploadedFiles, 5000); // Poll every 5 seconds
    return () => clearInterval(interval);
  }, []);

  // Fetch uploaded files from backend
  const fetchUploadedFiles = async () => {
    try {
      setIsLoadingFiles(true);
      const response = await fetch('http://localhost:8000/admin/files', {
        headers: getAuthHeaders()
      });

      if (response.ok) {
        const data = await response.json();
        setUploadedFiles(data.files || []);
      }
    } catch (err) {
      console.error('Error fetching files:', err);
    } finally {
      setIsLoadingFiles(false);
    }
  };

  // Get file icon based on file type
  const getFileIcon = (fileName) => {
    const extension = fileName.split('.').pop()?.toLowerCase();
    
    if (['jpg', 'jpeg', 'png', 'gif', 'webp'].includes(extension)) {
      return <Image className="h-5 w-5 text-blue-600" />;
    } else if (['mp4', 'avi', 'mov', 'wmv'].includes(extension)) {
      return <Video className="h-5 w-5 text-purple-600" />;
    } else if (['pdf', 'doc', 'docx', 'txt'].includes(extension)) {
      return <FileText className="h-5 w-5 text-red-600" />;
    } else {
      return <File className="h-5 w-5 text-gray-600" />;
    }
  };

  // Get status badge for file processing status
  const getStatusBadge = (status) => {
    const statusConfig = {
      uploaded: { color: 'bg-blue-100 text-blue-800', icon: Clock, text: 'Uploaded' },
      queued: { color: 'bg-yellow-100 text-yellow-800', icon: Clock, text: 'Queued' },
      processing: { color: 'bg-orange-100 text-orange-800', icon: Loader2, text: 'Processing' },
      completed: { color: 'bg-green-100 text-green-800', icon: CheckCircle, text: 'Completed' },
      failed: { color: 'bg-red-100 text-red-800', icon: XCircle, text: 'Failed' }
    };

    const config = statusConfig[status] || statusConfig.uploaded;
    const IconComponent = config.icon;

    return (
      <Badge className={`${config.color} flex items-center space-x-1`}>
        <IconComponent className={`h-3 w-3 ${status === 'processing' ? 'animate-spin' : ''}`} />
        <span>{config.text}</span>
      </Badge>
    );
  };

  // Format file size
  const formatFileSize = (bytes) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  // Format timestamp
  const formatTimestamp = (timestamp) => {
    return new Date(timestamp).toLocaleString();
  };

  // Handle file selection
  const handleFileSelect = (event) => {
    const files = Array.from(event.target.files);
    
    // Filter for PDF files only
    const pdfFiles = files.filter(file => file.name.toLowerCase().endsWith('.pdf'));
    const validFiles = pdfFiles.filter(file => file.size <= 50 * 1024 * 1024); // 50MB limit
    
    if (files.length !== pdfFiles.length) {
      setError('Only PDF files are allowed for processing');
    } else if (validFiles.length !== pdfFiles.length) {
      setError('Some files were too large (max 50MB per file)');
    } else {
      setError('');
    }
    
    setSelectedFiles(prev => [...prev, ...validFiles]);
  };

  // Remove file from selection
  const removeFile = (index) => {
    setSelectedFiles(prev => prev.filter((_, i) => i !== index));
  };

  // Handle file upload
  const handleUpload = async () => {
    if (selectedFiles.length === 0) {
      setError('Please select PDF files to upload');
      return;
    }

    setIsUploading(true);
    setError('');
    setSuccess('');
    setUploadProgress(0);

    try {
      const formData = new FormData();
      selectedFiles.forEach(file => {
        formData.append('files', file);
      });

      // Simulate upload progress
      const progressInterval = setInterval(() => {
        setUploadProgress(prev => {
          if (prev >= 90) {
            clearInterval(progressInterval);
            return 90;
          }
          return prev + 10;
        });
      }, 200);

            const response = await fetch("http://localhost:8000/upload/pdf", {
        method: 'POST',
        headers: getAuthHeaders(),
        body: formData
      });

      clearInterval(progressInterval);
      setUploadProgress(100);

      if (response.ok) {
        const result = await response.json();
        setSuccess(`Successfully uploaded ${selectedFiles.length} file(s). Processing started automatically.`);
        setSelectedFiles([]);
        setUploadProgress(0);
        
        // Refresh the files list
        setTimeout(() => {
          fetchUploadedFiles();
        }, 1000);
      } else {
        const errorData = await response.json();
        setError(errorData.detail || 'Upload failed');
      }
    } catch (err) {
      setError('Network error during upload: ' + err.message);
    } finally {
      setIsUploading(false);
    }
  };

  // View file logs
  const viewFileLogs = async (fileId) => {
    try {
      const response = await fetch(`http://localhost:8000/admin/files/${fileId}/logs`, {
        headers: getAuthHeaders()
      });

      if (response.ok) {
        const data = await response.json();
        // For now, just log to console. In a real app, you'd show this in a modal
        console.log('File logs:', data);
        alert(`File processing logs:\n${data.logs.map(log => `${log.timestamp}: ${log.message}`).join('\n')}`);
      }
    } catch (err) {
      console.error('Error fetching file logs:', err);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-3">
          <div className="bg-gradient-to-br from-orange-500 to-pink-500 p-2 rounded-lg shadow-md">
            <Upload className="h-6 w-6 text-white" />
          </div>
          <div>
            <h2 className="text-2xl font-bold bg-gradient-to-r from-orange-600 to-pink-600 bg-clip-text text-transparent">PDF File Upload & Processing</h2>
            <p className="text-gray-600">Upload learning materials for AI-powered search and analysis</p>
          </div>
        </div>
        <Button
          variant="outline"
          onClick={fetchUploadedFiles}
          disabled={isLoadingFiles}
          className="flex items-center space-x-2"
        >
          <RefreshCw className={`h-4 w-4 ${isLoadingFiles ? 'animate-spin' : ''}`} />
          <span>Refresh</span>
        </Button>
      </div>

      {/* Upload Area */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center space-x-2">
            <CloudUpload className="h-5 w-5" />
            <span>Upload PDF Files</span>
          </CardTitle>
          <CardDescription>
            Select PDF files to upload and process. Maximum file size: 50MB per file.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {error && (
            <Alert variant="destructive">
              <XCircle className="h-4 w-4" />
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}

          {success && (
            <Alert className="border-green-200 bg-green-50">
              <CheckCircle className="h-4 w-4 text-green-600" />
              <AlertDescription className="text-green-800">{success}</AlertDescription>
            </Alert>
          )}

          {/* File Input */}
          <div className="space-y-2">
            <Label htmlFor="file-upload">Select PDF Files</Label>
            <Input
              id="file-upload"
              type="file"
              multiple
              onChange={handleFileSelect}
              disabled={isUploading}
              accept=".pdf"
            />
            <p className="text-sm text-gray-500">
              Only PDF files are supported for processing and embedding generation
            </p>
          </div>

          {/* Upload Progress */}
          {isUploading && (
            <div className="space-y-2">
              <div className="flex items-center justify-between text-sm">
                <span>Uploading files...</span>
                <span>{uploadProgress}%</span>
              </div>
              <Progress value={uploadProgress} className="w-full" />
            </div>
          )}

          {/* Selected Files List */}
          {selectedFiles.length > 0 && (
            <div className="space-y-3">
              <h4 className="font-medium text-gray-900">Selected Files ({selectedFiles.length})</h4>
              <div className="space-y-2 max-h-60 overflow-y-auto">
                {selectedFiles.map((file, index) => (
                  <div key={index} className="flex items-center justify-between p-3 border rounded-lg bg-gray-50">
                    <div className="flex items-center space-x-3">
                      {getFileIcon(file.name)}
                      <div>
                        <div className="font-medium text-sm text-gray-900">{file.name}</div>
                        <div className="text-xs text-gray-500">{formatFileSize(file.size)}</div>
                      </div>
                    </div>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => removeFile(index)}
                      disabled={isUploading}
                      className="text-red-600 hover:text-red-700 hover:bg-red-50"
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Upload Button */}
          <Button 
            onClick={handleUpload} 
            disabled={selectedFiles.length === 0 || isUploading}
            className="w-full bg-gradient-to-r from-orange-600 to-pink-600 hover:from-orange-700 hover:to-pink-700 text-white shadow-md"
          >
            {isUploading ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Uploading...
              </>
            ) : (
              <>
                <Upload className="mr-2 h-4 w-4" />
                Upload {selectedFiles.length > 0 ? `${selectedFiles.length} PDF File(s)` : 'PDF Files'}
              </>
            )}
          </Button>
        </CardContent>
      </Card>

      {/* Uploaded Files Status */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center space-x-2">
            <FileText className="h-5 w-5" />
            <span>Uploaded Files & Processing Status</span>
          </CardTitle>
          <CardDescription>
            Monitor the processing status of your uploaded PDF files
          </CardDescription>
        </CardHeader>
        <CardContent>
          {isLoadingFiles ? (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="h-6 w-6 animate-spin mr-2" />
              <span>Loading files...</span>
            </div>
          ) : uploadedFiles.length === 0 ? (
            <div className="text-center py-8 text-gray-500">
              <FileText className="h-12 w-12 mx-auto mb-4 text-gray-300" />
              <p>No files uploaded yet</p>
              <p className="text-sm">Upload PDF files to see them here</p>
            </div>
          ) : (
            <div className="space-y-3">
              {uploadedFiles.map((file) => (
                <div key={file.id} className="flex items-center justify-between p-4 border rounded-lg hover:bg-gray-50">
                  <div className="flex items-center space-x-3 flex-1">
                    {getFileIcon(file.original_filename)}
                    <div className="flex-1">
                      <div className="font-medium text-sm text-gray-900">{file.original_filename}</div>
                      <div className="text-xs text-gray-500 space-x-4">
                        <span>{formatFileSize(file.file_size)}</span>
                        <span>Uploaded: {formatTimestamp(file.upload_timestamp)}</span>
                        {file.chunks_count > 0 && (
                          <span>Chunks: {file.chunks_count}</span>
                        )}
                        {file.embeddings_count > 0 && (
                          <span>Embeddings: {file.embeddings_count}</span>
                        )}
                      </div>
                      {file.error_message && (
                        <div className="text-xs text-red-600 mt-1">
                          <AlertTriangle className="h-3 w-3 inline mr-1" />
                          {file.error_message}
                        </div>
                      )}
                    </div>
                  </div>
                  <div className="flex items-center space-x-3">
                    {getStatusBadge(file.status)}
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => viewFileLogs(file.id)}
                      className="text-blue-600 hover:text-blue-700"
                    >
                      <Eye className="h-4 w-4" />
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Processing Guidelines */}
      <Card className="bg-blue-50 border-blue-200">
        <CardContent className="pt-6">
          <h4 className="font-semibold text-blue-900 mb-2">PDF Processing Information</h4>
          <ul className="text-sm text-blue-800 space-y-1">
            <li>• Only PDF files are accepted for processing</li>
            <li>• Maximum file size: 50MB per file</li>
            <li>• Files are automatically processed to extract text and generate embeddings</li>
            <li>• Processing time depends on file size and content complexity</li>
            <li>• Embeddings are stored in a vector database for AI query responses</li>
            <li>• You can monitor processing status in real-time above</li>
            <li>• Failed files can be re-uploaded after checking the error logs</li>
          </ul>
        </CardContent>
      </Card>
    </div>
  );
};
