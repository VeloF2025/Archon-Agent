# Auto-Accept Learning System for Archon

## Overview

The Auto-Accept Learning Agent enables intelligent automation by learning from your approval patterns. It monitors which actions you consistently approve or reject, builds confidence models, and can safely auto-approve similar actions in the future.

## Key Features

- **Pattern Recognition**: Learns from your approval/rejection decisions
- **Risk-Aware**: Never auto-approves destructive operations (DELETE, DEPLOYMENT)
- **Confidence-Based**: Only automates with high confidence (>90%)
- **Safety Boundaries**: Maintains strict constraints for sensitive operations
- **Audit Trail**: Complete logging of all automated decisions
- **Claude Integration**: Exports patterns for Claude to follow

## How It Works

### 1. Learning Phase
The agent observes your decisions and builds patterns:
- Records each approval/rejection
- Identifies consistent patterns
- Calculates confidence scores
- Creates auto-approval policies when confidence is high

### 2. Prediction Phase
When encountering similar actions:
- Checks against learned patterns
- Evaluates risk level
- Validates constraints
- Makes approval prediction with confidence score

### 3. Automation Phase
For high-confidence patterns:
- Auto-approves safe, consistent actions
- Logs all decisions for audit
- Allows easy override if needed

## Usage in Claude/Cursor

### Recording Approval Decisions

Every time you approve or reject an action, record it:

```javascript
archon:automation.record_approval(
  action_category="file_edit",
  action_details={
    file_path: "src/components/Button.tsx",
    changes: "Update button styles"
  },
  decision="approved"
)
```

### Checking Auto-Approval Eligibility

Before performing an action, check if it would be auto-approved:

```javascript
archon:automation.predict_approval(
  action_category="file_edit",
  action_details={
    file_path: "src/components/Card.tsx",
    changes: "Update card styles"
  }
)

// Response:
{
  decision: "auto_approved",
  confidence: 0.95,
  reason: "Auto-approved by policy with 95% confidence",
  auto_approve: true
}
```

### Getting Learned Patterns for Claude

Export patterns so Claude knows what to auto-approve:

```javascript
archon:automation.get_approval_patterns(
  confidence_threshold=0.8,
  export_format="claude"
)

// Response includes patterns Claude should follow
```

### Creating Manual Policies

Create policies for specific patterns you always want approved:

```javascript
archon:automation.create_policy(
  action_category="test_execution",
  pattern_details={
    file_pattern: "**/*.test.ts",
    command_pattern: "npm test*"
  },
  enabled=true,
  min_confidence=0.9
)
```

### Getting Automation Report

View automation effectiveness:

```javascript
archon:automation.get_report(
  time_period_days=7,
  include_recommendations=true
)

// Shows automation rate, time saved, top patterns, etc.
```

## Action Categories

The system tracks these action types:

- `file_read` - Reading files (usually safe)
- `file_write` - Writing to existing files
- `file_edit` - Editing file contents
- `file_create` - Creating new files
- `file_delete` - Deleting files (NEVER auto-approved)
- `code_execution` - Running code
- `bash_command` - Shell commands
- `git_operation` - Git commands
- `api_call` - External API calls
- `test_execution` - Running tests

## Risk Levels

Actions are classified by risk:

- **SAFE**: Can be auto-approved after pattern established
- **LOW**: Requires high confidence for auto-approval
- **MEDIUM**: Requires very high confidence and constraints
- **HIGH**: Requires explicit pattern and safety checks
- **CRITICAL**: NEVER auto-approved (deletions, deployments)

## Safety Features

### Never Auto-Approved
- File deletions
- Production deployments
- Operations on sensitive files (.env, secrets, keys)
- Database destructive operations

### High-Risk Patterns
- `**/node_modules/**`
- `**/.env*`
- `**/secrets/**`
- `**/*.key`
- `**/*.pem`

### Constraints
Each policy can have constraints:
- Maximum file size
- Allowed paths only
- Time windows (business hours)
- Required context

## Best Practices

1. **Start Conservative**: Let the system learn for a week before enabling auto-approval
2. **Review Patterns**: Regularly check learned patterns and adjust policies
3. **Set Boundaries**: Define clear excluded paths and constraints
4. **Monitor Reports**: Check automation reports weekly
5. **Audit Decisions**: Review auto-approved actions periodically

## Example Workflow

### Initial Setup
```javascript
// 1. Start recording your decisions
archon:automation.record_approval(
  action_category="file_edit",
  action_details={file_path: "src/index.ts"},
  decision="approved"
)

// 2. After 5-10 similar approvals, check patterns
archon:automation.get_approval_patterns()

// 3. Review and enable policies
archon:automation.create_policy(
  action_category="file_edit",
  pattern_details={file_pattern: "src/**/*.ts"},
  enabled=true
)
```

### During Development
```javascript
// Before each action, check if auto-approved
const approval = archon:automation.predict_approval(
  action_category="file_edit",
  action_details={file_path: "src/utils/helper.ts"}
)

if (approval.auto_approve) {
  // Proceed without asking
  console.log(`Auto-approved: ${approval.reason}`)
} else {
  // Ask for approval as usual
  console.log(`Manual approval needed: ${approval.reason}`)
}
```

### Weekly Review
```javascript
// Get automation report
const report = archon:automation.get_report(time_period_days=7)

console.log(`Automation rate: ${report.automation_rate}%`)
console.log(`Time saved: ${report.time_saved_seconds} seconds`)
console.log(`Top patterns:`, report.top_patterns)
console.log(`Recommendations:`, report.recommendations)
```

## Integration with Claude

Claude can use the learned patterns to know what you typically approve:

1. **Export Patterns**: Claude calls `get_approval_patterns()` at session start
2. **Check Before Actions**: Claude checks `predict_approval()` before each action
3. **Record Decisions**: Claude records your decisions with `record_approval()`
4. **Learn Continuously**: Patterns improve over time

## Privacy & Security

- All patterns are stored locally in your Archon instance
- No approval data is sent externally
- Sensitive file patterns are never auto-approved
- Complete audit trail for compliance
- Easy rollback of any auto-approved action

## Troubleshooting

### Pattern Not Learning
- Ensure minimum 5 occurrences of similar actions
- Check confidence threshold (default 90%)
- Verify action details are consistent

### Auto-Approval Not Working
- Check if action category is in never-auto-approve list
- Verify pattern confidence is above threshold
- Review constraints and excluded paths

### Too Many Manual Approvals
- Lower confidence threshold slightly (min 85%)
- Create manual policies for common patterns
- Review and adjust constraints

## Future Enhancements

- Team pattern sharing
- Time-based pattern decay
- Context-aware approvals
- Integration with CI/CD pipelines
- Machine learning model improvements

---

**Note**: The Auto-Accept Learning Agent is designed with safety as the top priority. It will never compromise security for convenience and maintains strict boundaries around destructive operations.