package shared

import "fmt"

const DefaultLogPrefix = "sdat"
const maxLogLen = 256

// AuditLogger emits structured audit entries.
type AuditLogger struct {
	Prefix string
}

// LogEvent formats an audit event message.
func (l *AuditLogger) LogEvent(action string) string {
	msg := fmt.Sprintf("[%s] %s", l.Prefix, action)
	if len(msg) > maxLogLen {
		return msg[:maxLogLen]
	}
	return msg
}

// FormatTag formats a diagnostic tag.
func FormatTag(tag string) string {
	return fmt.Sprintf("%s:%s", DefaultLogPrefix, tag)
}
