# Life Arrow V1 - Code Implementation Examples

## Core Service Implementation

### DelphiScanService - Auto-Matching Logic
```typescript
// src/features/scans/api/delphiScanService.ts

import { clientService } from '../../clients/api/clientService';

export const delphiScanService = {
  async createScan(scanData: Omit<DelphiScan, 'id'>) {
    try {
      // Auto-match logic
      let clientId = null;
      let clientName = null;
      let isMatched = false;

      if (scanData.clientName?.trim()) {
        const matchedClient = await clientService.findByNameOrId(scanData.clientName.trim());
        if (matchedClient) {
          clientId = matchedClient.id;
          clientName = matchedClient.name;
          isMatched = true;
        }
      }

      // Calculate EPD and EBC
      const { epdPercentage, ebc } = calculateEPDAndEBC(scanData.pathCodes);

      const newScan = {
        ...scanData,
        clientId,
        clientName,
        isMatched,
        epdPercentage,
        ebc,
        createdAt: serverTimestamp(),
        updatedAt: serverTimestamp()
      };

      const docRef = await addDoc(collection(db, 'delphiScans'), newScan);
      return { id: docRef.id, ...newScan };
    } catch (error) {
      console.error('Error creating scan:', error);
      throw error;
    }
  }
};
```

### EPD/EBC Analysis Engine
```typescript
// src/features/scans/services/analysisEngine.ts

interface PathRange {
  color: string;
  min: number;
  max: number;
}

const PATH_RANGES: PathRange[] = [
  { color: 'Red', min: 1020, max: 1024 },
  { color: 'Orange', min: 1025, max: 1029 },
  { color: 'Yellow', min: 1030, max: 1034 },
  { color: 'Green', min: 1035, max: 1039 },
  { color: 'Cyan', min: 1040, max: 1044 },
  { color: 'Blue', min: 1045, max: 1049 },
  { color: 'Violet', min: 1050, max: 1054 }
];

export function calculateEPDAndEBC(pathCodes: number[]) {
  // Count unique positive paths (max 1 per color)
  const positivePathsByColor = new Set<string>();
  
  pathCodes.forEach(code => {
    const pathRange = PATH_RANGES.find(range => 
      code >= range.min && code <= range.max
    );
    if (pathRange) {
      positivePathsByColor.add(pathRange.color);
    }
  });

  // EPD: Count positive paths / 5 * 100% (max 5 colors)
  const positivePathCount = Math.min(positivePathsByColor.size, 5);
  const epdPercentage = (positivePathCount / 5) * 100;

  // EBC: Emotional Balance Classification
  const ebc = epdPercentage <= 39 ? -1 : 
             epdPercentage <= 60 ? 0 : 1;

  return { epdPercentage, ebc };
}

export function calculateColorDistribution(pathCodes: number[]) {
  const distribution = PATH_RANGES.map(range => {
    const codesInRange = pathCodes.filter(code => 
      code >= range.min && code <= range.max
    );
    const percentage = codesInRange.length > 0 ? 
      (1 / 5) * 100 : 0; // EPD methodology
    
    return {
      color: range.color,
      percentage,
      hasPath: codesInRange.length > 0
    };
  });

  return distribution;
}
```

## React Component Patterns

### Custom Confirmation Dialog
```typescript
// src/features/scans/components/ConfirmDialog.tsx

import React from 'react';

interface ConfirmDialogProps {
  isOpen: boolean;
  title?: string;
  message: string;
  confirmText?: string;
  cancelText?: string;
  onConfirm: () => void;
  onCancel: () => void;
}

export const ConfirmDialog: React.FC<ConfirmDialogProps> = ({
  isOpen,
  title = 'Confirm Action',
  message,
  confirmText = 'Confirm',
  cancelText = 'Cancel',
  onConfirm,
  onCancel
}) => {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg p-6 max-w-md w-full mx-4">
        <h3 className="text-lg font-semibold mb-4">{title}</h3>
        <p className="text-gray-600 mb-6">{message}</p>
        <div className="flex justify-end space-x-3">
          <button
            onClick={onCancel}
            className="px-4 py-2 text-gray-600 border border-gray-300 rounded hover:bg-gray-50"
          >
            {cancelText}
          </button>
          <button
            onClick={onConfirm}
            className="px-4 py-2 bg-red-600 text-white rounded hover:bg-red-700"
          >
            {confirmText}
          </button>
        </div>
      </div>
    </div>
  );
};
```

### Scan Management Component with Unmatch/Rematch
```typescript
// src/features/scans/components/DelphiScanManagement.tsx (key sections)

const DelphiScanManagement = () => {
  const [showConfirm, setShowConfirm] = useState(false);
  const [actionType, setActionType] = useState<'delete' | 'unmatch' | null>(null);
  const [selectedScan, setSelectedScan] = useState<DelphiScan | null>(null);

  const handleUnmatch = async (scan: DelphiScan) => {
    try {
      await delphiScanService.unmatchScan(scan.id);
      toast.success('Scan unmatched successfully');
    } catch (error) {
      console.error('Error unmatching scan:', error);
      toast.error('Failed to unmatch scan');
    }
  };

  const handleRematch = async (scanId: string, newClientName: string) => {
    try {
      await delphiScanService.rematchScan(scanId, newClientName);
      toast.success('Scan rematched successfully');
    } catch (error) {
      console.error('Error rematching scan:', error);
      toast.error('Failed to rematch scan');
    }
  };

  const confirmAction = async () => {
    if (!selectedScan) return;

    try {
      switch (actionType) {
        case 'delete':
          await delphiScanService.deleteScan(selectedScan.id);
          toast.success('Scan deleted successfully');
          break;
        case 'unmatch':
          await handleUnmatch(selectedScan);
          break;
      }
    } catch (error) {
      console.error(`Error ${actionType}ing scan:`, error);
      toast.error(`Failed to ${actionType} scan`);
    } finally {
      setShowConfirm(false);
      setActionType(null);
      setSelectedScan(null);
    }
  };

  return (
    <div>
      {/* Scan list and management UI */}
      
      <ConfirmDialog
        isOpen={showConfirm}
        title={actionType === 'delete' ? 'Delete Scan' : 'Unmatch Scan'}
        message={
          actionType === 'delete' 
            ? 'Are you sure you want to delete this scan? This action cannot be undone.'
            : 'Are you sure you want to unmatch this scan from the client?'
        }
        onConfirm={confirmAction}
        onCancel={() => setShowConfirm(false)}
      />
    </div>
  );
};
```

### Unmatched Scans Basket
```typescript
// src/features/scans/components/UnmatchedScansBasket.tsx

const UnmatchedScansBasket = () => {
  const [unmatchedScans, setUnmatchedScans] = useState<DelphiScan[]>([]);
  const [selectedClient, setSelectedClient] = useState<string>('');

  useEffect(() => {
    const unsubscribe = delphiScanService.getUnmatchedScansRealtime((scans) => {
      setUnmatchedScans(scans);
    });

    return unsubscribe;
  }, []);

  const handleAssignToClient = async (scanId: string, clientName: string) => {
    try {
      await delphiScanService.rematchScan(scanId, clientName);
      toast.success('Scan assigned to client successfully');
    } catch (error) {
      console.error('Error assigning scan:', error);
      toast.error('Failed to assign scan to client');
    }
  };

  return (
    <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
      <h3 className="text-lg font-semibold text-yellow-800 mb-4">
        Unmatched Scans ({unmatchedScans.length})
      </h3>
      
      {unmatchedScans.map(scan => (
        <div key={scan.id} className="bg-white rounded p-3 mb-2 shadow-sm">
          <div className="flex justify-between items-center">
            <div>
              <p className="font-medium">{scan.clientName || 'No name provided'}</p>
              <p className="text-sm text-gray-600">
                {scan.scanDate?.toDate().toLocaleDateString()} - EPD: {scan.epdPercentage}%
              </p>
            </div>
            <div className="flex space-x-2">
              <input
                type="text"
                placeholder="Enter client name"
                className="px-3 py-1 border rounded text-sm"
                onKeyPress={(e) => {
                  if (e.key === 'Enter') {
                    handleAssignToClient(scan.id, e.currentTarget.value);
                    e.currentTarget.value = '';
                  }
                }}
              />
            </div>
          </div>
        </div>
      ))}
    </div>
  );
};
```

## Firebase Security Rules

### Delphi Scans Security
```javascript
// firestore.rules

rules_version = '2';
service cloud.firestore {
  match /databases/{database}/documents {
    // Helper function to check if user has staff role
    function hasStaffRole(userId) {
      return exists(/databases/$(database)/documents/users/$(userId)) &&
             get(/databases/$(database)/documents/users/$(userId)).data.role == 'staff';
    }

    // Delphi Scans - Staff can CRUD their own scans
    match /delphiScans/{scanId} {
      allow read: if request.auth != null && hasStaffRole(request.auth.uid);
      
      allow create: if request.auth != null && 
        hasStaffRole(request.auth.uid) &&
        request.resource.data.staffId == request.auth.uid;
      
      allow update: if request.auth != null && 
        hasStaffRole(request.auth.uid) &&
        resource.data.staffId == request.auth.uid;
      
      allow delete: if request.auth != null && 
        hasStaffRole(request.auth.uid) &&
        resource.data.staffId == request.auth.uid;
    }
  }
}
```

## Real-time Data Patterns

### Real-time Scan Listener
```typescript
// Real-time listener with proper cleanup
export const getUnmatchedScansRealtime = (callback: (scans: DelphiScan[]) => void) => {
  const q = query(
    collection(db, 'delphiScans'),
    where('isMatched', '==', false),
    orderBy('createdAt', 'desc')
  );

  return onSnapshot(q, (snapshot) => {
    const scans = snapshot.docs.map(doc => ({
      id: doc.id,
      ...doc.data()
    })) as DelphiScan[];
    
    callback(scans);
  }, (error) => {
    console.error('Error listening to unmatched scans:', error);
  });
};
```

## Error Handling Patterns

### Service Error Handling
```typescript
// Consistent error handling across services
try {
  const result = await someOperation();
  return result;
} catch (error) {
  console.error('Detailed error context:', {
    operation: 'createScan',
    data: scanData,
    error: error.message,
    timestamp: new Date().toISOString()
  });
  
  // Re-throw with context for UI handling
  throw new Error(`Failed to create scan: ${error.message}`);
}
```

### Component Error Boundaries
```typescript
// Error handling in components
const [error, setError] = useState<string | null>(null);
const [loading, setLoading] = useState(false);

const handleAsyncOperation = async () => {
  setLoading(true);
  setError(null);
  
  try {
    await someAsyncOperation();
    toast.success('Operation completed successfully');
  } catch (err) {
    const errorMessage = err instanceof Error ? err.message : 'An unexpected error occurred';
    setError(errorMessage);
    toast.error(errorMessage);
  } finally {
    setLoading(false);
  }
};
```

---

**Code Quality Standards Applied:**
- TypeScript strict mode
- Comprehensive error handling
- Real-time data synchronization
- Security-first design
- Performance optimizations
- Consistent patterns across codebase