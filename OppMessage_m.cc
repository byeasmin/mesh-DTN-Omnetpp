//
// Generated file, do not edit! Created by opp_msgtool 6.4 from OppMessage.msg.
//

// Disable warnings about unused variables, empty switch stmts, etc:
#ifdef _MSC_VER
#  pragma warning(disable:4101)
#  pragma warning(disable:4065)
#endif

#if defined(__clang__)
#  pragma clang diagnostic ignored "-Wshadow"
#  pragma clang diagnostic ignored "-Wconversion"
#  pragma clang diagnostic ignored "-Wunused-parameter"
#  pragma clang diagnostic ignored "-Wc++98-compat"
#  pragma clang diagnostic ignored "-Wunreachable-code-break"
#  pragma clang diagnostic ignored "-Wold-style-cast"
#elif defined(__GNUC__)
#  pragma GCC diagnostic ignored "-Wshadow"
#  pragma GCC diagnostic ignored "-Wconversion"
#  pragma GCC diagnostic ignored "-Wunused-parameter"
#  pragma GCC diagnostic ignored "-Wold-style-cast"
#  pragma GCC diagnostic ignored "-Wsuggest-attribute=noreturn"
#  pragma GCC diagnostic ignored "-Wfloat-conversion"
#endif

#include <iostream>
#include <sstream>
#include <memory>
#include <type_traits>
#include "OppMessage_m.h"

namespace omnetpp {

// Template pack/unpack rules. They are declared *after* a1l type-specific pack functions for multiple reasons.
// They are in the omnetpp namespace, to allow them to be found by argument-dependent lookup via the cCommBuffer argument

// Packing/unpacking an std::vector
template<typename T, typename A>
void doParsimPacking(omnetpp::cCommBuffer *buffer, const std::vector<T,A>& v)
{
    int n = v.size();
    doParsimPacking(buffer, n);
    for (int i = 0; i < n; i++)
        doParsimPacking(buffer, v[i]);
}

template<typename T, typename A>
void doParsimUnpacking(omnetpp::cCommBuffer *buffer, std::vector<T,A>& v)
{
    int n;
    doParsimUnpacking(buffer, n);
    v.resize(n);
    for (int i = 0; i < n; i++)
        doParsimUnpacking(buffer, v[i]);
}

// Packing/unpacking an std::list
template<typename T, typename A>
void doParsimPacking(omnetpp::cCommBuffer *buffer, const std::list<T,A>& l)
{
    doParsimPacking(buffer, (int)l.size());
    for (typename std::list<T,A>::const_iterator it = l.begin(); it != l.end(); ++it)
        doParsimPacking(buffer, (T&)*it);
}

template<typename T, typename A>
void doParsimUnpacking(omnetpp::cCommBuffer *buffer, std::list<T,A>& l)
{
    int n;
    doParsimUnpacking(buffer, n);
    for (int i = 0; i < n; i++) {
        l.push_back(T());
        doParsimUnpacking(buffer, l.back());
    }
}

// Packing/unpacking an std::set
template<typename T, typename Tr, typename A>
void doParsimPacking(omnetpp::cCommBuffer *buffer, const std::set<T,Tr,A>& s)
{
    doParsimPacking(buffer, (int)s.size());
    for (typename std::set<T,Tr,A>::const_iterator it = s.begin(); it != s.end(); ++it)
        doParsimPacking(buffer, *it);
}

template<typename T, typename Tr, typename A>
void doParsimUnpacking(omnetpp::cCommBuffer *buffer, std::set<T,Tr,A>& s)
{
    int n;
    doParsimUnpacking(buffer, n);
    for (int i = 0; i < n; i++) {
        T x;
        doParsimUnpacking(buffer, x);
        s.insert(x);
    }
}

// Packing/unpacking an std::map
template<typename K, typename V, typename Tr, typename A>
void doParsimPacking(omnetpp::cCommBuffer *buffer, const std::map<K,V,Tr,A>& m)
{
    doParsimPacking(buffer, (int)m.size());
    for (typename std::map<K,V,Tr,A>::const_iterator it = m.begin(); it != m.end(); ++it) {
        doParsimPacking(buffer, it->first);
        doParsimPacking(buffer, it->second);
    }
}

template<typename K, typename V, typename Tr, typename A>
void doParsimUnpacking(omnetpp::cCommBuffer *buffer, std::map<K,V,Tr,A>& m)
{
    int n;
    doParsimUnpacking(buffer, n);
    for (int i = 0; i < n; i++) {
        K k; V v;
        doParsimUnpacking(buffer, k);
        doParsimUnpacking(buffer, v);
        m[k] = v;
    }
}

// Default pack/unpack function for arrays
template<typename T>
void doParsimArrayPacking(omnetpp::cCommBuffer *b, const T *t, int n)
{
    for (int i = 0; i < n; i++)
        doParsimPacking(b, t[i]);
}

template<typename T>
void doParsimArrayUnpacking(omnetpp::cCommBuffer *b, T *t, int n)
{
    for (int i = 0; i < n; i++)
        doParsimUnpacking(b, t[i]);
}

// Default rule to prevent compiler from choosing base class' doParsimPacking() function
template<typename T>
void doParsimPacking(omnetpp::cCommBuffer *, const T& t)
{
    throw omnetpp::cRuntimeError("Parsim error: No doParsimPacking() function for type %s", omnetpp::opp_typename(typeid(t)));
}

template<typename T>
void doParsimUnpacking(omnetpp::cCommBuffer *, T& t)
{
    throw omnetpp::cRuntimeError("Parsim error: No doParsimUnpacking() function for type %s", omnetpp::opp_typename(typeid(t)));
}

}  // namespace omnetpp


template<typename T>
std::string toStringIfPrintable(const T& t) {
    if constexpr (omnetpp::internal::is_printable<T>::value) {
        std::ostringstream os;
        os << t;
        return os.str();
    }
    return omnetpp::cClassDescriptor::UNPRINTABLE;
}

template<typename T>
bool fromStringIfExtractable(T& t, const char *s) {
    if constexpr (omnetpp::internal::is_extractable<T>::value) {
        std::istringstream is(s);
        is >> t;
        return true;
    }
    return false;
}

Register_Class(OppMessage)

OppMessage::OppMessage(const char *name, short kind) : ::omnetpp::cPacket(name, kind)
{
}

OppMessage::OppMessage(const OppMessage& other) : ::omnetpp::cPacket(other)
{
    copy(other);
}

OppMessage::~OppMessage()
{
}

OppMessage& OppMessage::operator=(const OppMessage& other)
{
    if (this == &other) return *this;
    ::omnetpp::cPacket::operator=(other);
    copy(other);
    return *this;
}

void OppMessage::copy(const OppMessage& other)
{
    this->msgId = other.msgId;
    this->srcId = other.srcId;
    this->dstId = other.dstId;
    this->hopCount = other.hopCount;
    this->maxHops = other.maxHops;
    this->createTime = other.createTime;
    this->isEmergency_ = other.isEmergency_;
    this->priority = other.priority;
    this->ttl = other.ttl;
    this->sprayCopies = other.sprayCopies;
    this->msgType = other.msgType;
    this->srcPosX = other.srcPosX;
    this->srcPosY = other.srcPosY;
}

void OppMessage::parsimPack(omnetpp::cCommBuffer *b) const
{
    ::omnetpp::cPacket::parsimPack(b);
    doParsimPacking(b,this->msgId);
    doParsimPacking(b,this->srcId);
    doParsimPacking(b,this->dstId);
    doParsimPacking(b,this->hopCount);
    doParsimPacking(b,this->maxHops);
    doParsimPacking(b,this->createTime);
    doParsimPacking(b,this->isEmergency_);
    doParsimPacking(b,this->priority);
    doParsimPacking(b,this->ttl);
    doParsimPacking(b,this->sprayCopies);
    doParsimPacking(b,this->msgType);
    doParsimPacking(b,this->srcPosX);
    doParsimPacking(b,this->srcPosY);
}

void OppMessage::parsimUnpack(omnetpp::cCommBuffer *b)
{
    ::omnetpp::cPacket::parsimUnpack(b);
    doParsimUnpacking(b,this->msgId);
    doParsimUnpacking(b,this->srcId);
    doParsimUnpacking(b,this->dstId);
    doParsimUnpacking(b,this->hopCount);
    doParsimUnpacking(b,this->maxHops);
    doParsimUnpacking(b,this->createTime);
    doParsimUnpacking(b,this->isEmergency_);
    doParsimUnpacking(b,this->priority);
    doParsimUnpacking(b,this->ttl);
    doParsimUnpacking(b,this->sprayCopies);
    doParsimUnpacking(b,this->msgType);
    doParsimUnpacking(b,this->srcPosX);
    doParsimUnpacking(b,this->srcPosY);
}

int OppMessage::getMsgId() const
{
    return this->msgId;
}

void OppMessage::setMsgId(int msgId)
{
    this->msgId = msgId;
}

int OppMessage::getSrcId() const
{
    return this->srcId;
}

void OppMessage::setSrcId(int srcId)
{
    this->srcId = srcId;
}

int OppMessage::getDstId() const
{
    return this->dstId;
}

void OppMessage::setDstId(int dstId)
{
    this->dstId = dstId;
}

int OppMessage::getHopCount() const
{
    return this->hopCount;
}

void OppMessage::setHopCount(int hopCount)
{
    this->hopCount = hopCount;
}

int OppMessage::getMaxHops() const
{
    return this->maxHops;
}

void OppMessage::setMaxHops(int maxHops)
{
    this->maxHops = maxHops;
}

double OppMessage::getCreateTime() const
{
    return this->createTime;
}

void OppMessage::setCreateTime(double createTime)
{
    this->createTime = createTime;
}

bool OppMessage::isEmergency() const
{
    return this->isEmergency_;
}

void OppMessage::setIsEmergency(bool isEmergency)
{
    this->isEmergency_ = isEmergency;
}

int OppMessage::getPriority() const
{
    return this->priority;
}

void OppMessage::setPriority(int priority)
{
    this->priority = priority;
}

int OppMessage::getTtl() const
{
    return this->ttl;
}

void OppMessage::setTtl(int ttl)
{
    this->ttl = ttl;
}

int OppMessage::getSprayCopies() const
{
    return this->sprayCopies;
}

void OppMessage::setSprayCopies(int sprayCopies)
{
    this->sprayCopies = sprayCopies;
}

int OppMessage::getMsgType() const
{
    return this->msgType;
}

void OppMessage::setMsgType(int msgType)
{
    this->msgType = msgType;
}

double OppMessage::getSrcPosX() const
{
    return this->srcPosX;
}

void OppMessage::setSrcPosX(double srcPosX)
{
    this->srcPosX = srcPosX;
}

double OppMessage::getSrcPosY() const
{
    return this->srcPosY;
}

void OppMessage::setSrcPosY(double srcPosY)
{
    this->srcPosY = srcPosY;
}

class OppMessageDescriptor : public omnetpp::cClassDescriptor
{
  private:
    mutable const char **propertyNames;
    enum FieldConstants {
        FIELD_msgId,
        FIELD_srcId,
        FIELD_dstId,
        FIELD_hopCount,
        FIELD_maxHops,
        FIELD_createTime,
        FIELD_isEmergency,
        FIELD_priority,
        FIELD_ttl,
        FIELD_sprayCopies,
        FIELD_msgType,
        FIELD_srcPosX,
        FIELD_srcPosY,
    };
  public:
    OppMessageDescriptor();
    virtual ~OppMessageDescriptor();

    virtual bool doesSupport(omnetpp::cObject *obj) const override;
    virtual const char **getPropertyNames() const override;
    virtual const char *getProperty(const char *propertyName) const override;
    virtual std::string getValueAsString(omnetpp::any_ptr object) const override;
    virtual void setValueAsString(omnetpp::any_ptr object, const char *value) const override;
    virtual int getFieldCount() const override;
    virtual const char *getFieldName(int field) const override;
    virtual int findField(const char *fieldName) const override;
    virtual unsigned int getFieldTypeFlags(int field) const override;
    virtual const char *getFieldTypeString(int field) const override;
    virtual const char **getFieldPropertyNames(int field) const override;
    virtual const char *getFieldProperty(int field, const char *propertyName) const override;
    virtual int getFieldArraySize(omnetpp::any_ptr object, int field) const override;
    virtual void setFieldArraySize(omnetpp::any_ptr object, int field, int size) const override;

    virtual const char *getFieldDynamicTypeString(omnetpp::any_ptr object, int field, int i) const override;
    virtual std::string getFieldValueAsString(omnetpp::any_ptr object, int field, int i) const override;
    virtual void setFieldValueAsString(omnetpp::any_ptr object, int field, int i, const char *value) const override;
    virtual omnetpp::cValue getFieldValue(omnetpp::any_ptr object, int field, int i) const override;
    virtual void setFieldValue(omnetpp::any_ptr object, int field, int i, const omnetpp::cValue& value) const override;

    virtual const char *getFieldStructName(int field) const override;
    virtual omnetpp::any_ptr getFieldStructValuePointer(omnetpp::any_ptr object, int field, int i) const override;
    virtual void setFieldStructValuePointer(omnetpp::any_ptr object, int field, int i, omnetpp::any_ptr ptr) const override;
};

Register_ClassDescriptor(OppMessageDescriptor)

OppMessageDescriptor::OppMessageDescriptor() : omnetpp::cClassDescriptor(omnetpp::opp_typename(typeid(OppMessage)), "omnetpp::cPacket")
{
    propertyNames = nullptr;
}

OppMessageDescriptor::~OppMessageDescriptor()
{
    delete[] propertyNames;
}

bool OppMessageDescriptor::doesSupport(omnetpp::cObject *obj) const
{
    return dynamic_cast<OppMessage *>(obj)!=nullptr;
}

const char **OppMessageDescriptor::getPropertyNames() const
{
    if (!propertyNames) {
        static const char *names[] = {  nullptr };
        omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
        const char **baseNames = base ? base->getPropertyNames() : nullptr;
        propertyNames = mergeLists(baseNames, names);
    }
    return propertyNames;
}

const char *OppMessageDescriptor::getProperty(const char *propertyName) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    return base ? base->getProperty(propertyName) : nullptr;
}

std::string OppMessageDescriptor::getValueAsString(omnetpp::any_ptr object) const
{
    OppMessage *pp = omnetpp::fromAnyPtr<OppMessage>(object); (void)pp;
    return ((cObject*)pp)->str();
}

void OppMessageDescriptor::setValueAsString(omnetpp::any_ptr object, const char *value) const
{
    OppMessage *pp = omnetpp::fromAnyPtr<OppMessage>(object); (void)pp;
    if (!fromStringIfExtractable(*pp, value))
        cClassDescriptor::setValueAsString(object, value);
}

int OppMessageDescriptor::getFieldCount() const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    return base ? 13+base->getFieldCount() : 13;
}

unsigned int OppMessageDescriptor::getFieldTypeFlags(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldTypeFlags(field);
        field -= base->getFieldCount();
    }
    static unsigned int fieldTypeFlags[] = {
        FD_ISEDITABLE,    // FIELD_msgId
        FD_ISEDITABLE,    // FIELD_srcId
        FD_ISEDITABLE,    // FIELD_dstId
        FD_ISEDITABLE,    // FIELD_hopCount
        FD_ISEDITABLE,    // FIELD_maxHops
        FD_ISEDITABLE,    // FIELD_createTime
        FD_ISEDITABLE,    // FIELD_isEmergency
        FD_ISEDITABLE,    // FIELD_priority
        FD_ISEDITABLE,    // FIELD_ttl
        FD_ISEDITABLE,    // FIELD_sprayCopies
        FD_ISEDITABLE,    // FIELD_msgType
        FD_ISEDITABLE,    // FIELD_srcPosX
        FD_ISEDITABLE,    // FIELD_srcPosY
    };
    return (field >= 0 && field < 13) ? fieldTypeFlags[field] : 0;
}

const char *OppMessageDescriptor::getFieldName(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldName(field);
        field -= base->getFieldCount();
    }
    static const char *fieldNames[] = {
        "msgId",
        "srcId",
        "dstId",
        "hopCount",
        "maxHops",
        "createTime",
        "isEmergency",
        "priority",
        "ttl",
        "sprayCopies",
        "msgType",
        "srcPosX",
        "srcPosY",
    };
    return (field >= 0 && field < 13) ? fieldNames[field] : nullptr;
}

int OppMessageDescriptor::findField(const char *fieldName) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    int baseIndex = base ? base->getFieldCount() : 0;
    if (strcmp(fieldName, "msgId") == 0) return baseIndex + 0;
    if (strcmp(fieldName, "srcId") == 0) return baseIndex + 1;
    if (strcmp(fieldName, "dstId") == 0) return baseIndex + 2;
    if (strcmp(fieldName, "hopCount") == 0) return baseIndex + 3;
    if (strcmp(fieldName, "maxHops") == 0) return baseIndex + 4;
    if (strcmp(fieldName, "createTime") == 0) return baseIndex + 5;
    if (strcmp(fieldName, "isEmergency") == 0) return baseIndex + 6;
    if (strcmp(fieldName, "priority") == 0) return baseIndex + 7;
    if (strcmp(fieldName, "ttl") == 0) return baseIndex + 8;
    if (strcmp(fieldName, "sprayCopies") == 0) return baseIndex + 9;
    if (strcmp(fieldName, "msgType") == 0) return baseIndex + 10;
    if (strcmp(fieldName, "srcPosX") == 0) return baseIndex + 11;
    if (strcmp(fieldName, "srcPosY") == 0) return baseIndex + 12;
    return base ? base->findField(fieldName) : -1;
}

const char *OppMessageDescriptor::getFieldTypeString(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldTypeString(field);
        field -= base->getFieldCount();
    }
    static const char *fieldTypeStrings[] = {
        "int",    // FIELD_msgId
        "int",    // FIELD_srcId
        "int",    // FIELD_dstId
        "int",    // FIELD_hopCount
        "int",    // FIELD_maxHops
        "double",    // FIELD_createTime
        "bool",    // FIELD_isEmergency
        "int",    // FIELD_priority
        "int",    // FIELD_ttl
        "int",    // FIELD_sprayCopies
        "int",    // FIELD_msgType
        "double",    // FIELD_srcPosX
        "double",    // FIELD_srcPosY
    };
    return (field >= 0 && field < 13) ? fieldTypeStrings[field] : nullptr;
}

const char **OppMessageDescriptor::getFieldPropertyNames(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldPropertyNames(field);
        field -= base->getFieldCount();
    }
    switch (field) {
        default: return nullptr;
    }
}

const char *OppMessageDescriptor::getFieldProperty(int field, const char *propertyName) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldProperty(field, propertyName);
        field -= base->getFieldCount();
    }
    switch (field) {
        default: return nullptr;
    }
}

int OppMessageDescriptor::getFieldArraySize(omnetpp::any_ptr object, int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldArraySize(object, field);
        field -= base->getFieldCount();
    }
    OppMessage *pp = omnetpp::fromAnyPtr<OppMessage>(object); (void)pp;
    switch (field) {
        default: return 0;
    }
}

void OppMessageDescriptor::setFieldArraySize(omnetpp::any_ptr object, int field, int size) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount()){
            base->setFieldArraySize(object, field, size);
            return;
        }
        field -= base->getFieldCount();
    }
    OppMessage *pp = omnetpp::fromAnyPtr<OppMessage>(object); (void)pp;
    switch (field) {
        default: throw omnetpp::cRuntimeError("Cannot set array size of field %d of class 'OppMessage'", field);
    }
}

const char *OppMessageDescriptor::getFieldDynamicTypeString(omnetpp::any_ptr object, int field, int i) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldDynamicTypeString(object,field,i);
        field -= base->getFieldCount();
    }
    OppMessage *pp = omnetpp::fromAnyPtr<OppMessage>(object); (void)pp;
    switch (field) {
        default: return nullptr;
    }
}

std::string OppMessageDescriptor::getFieldValueAsString(omnetpp::any_ptr object, int field, int i) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldValueAsString(object,field,i);
        field -= base->getFieldCount();
    }
    OppMessage *pp = omnetpp::fromAnyPtr<OppMessage>(object); (void)pp;
    switch (field) {
        case FIELD_msgId: return long2string(pp->getMsgId());
        case FIELD_srcId: return long2string(pp->getSrcId());
        case FIELD_dstId: return long2string(pp->getDstId());
        case FIELD_hopCount: return long2string(pp->getHopCount());
        case FIELD_maxHops: return long2string(pp->getMaxHops());
        case FIELD_createTime: return double2string(pp->getCreateTime());
        case FIELD_isEmergency: return bool2string(pp->isEmergency());
        case FIELD_priority: return long2string(pp->getPriority());
        case FIELD_ttl: return long2string(pp->getTtl());
        case FIELD_sprayCopies: return long2string(pp->getSprayCopies());
        case FIELD_msgType: return long2string(pp->getMsgType());
        case FIELD_srcPosX: return double2string(pp->getSrcPosX());
        case FIELD_srcPosY: return double2string(pp->getSrcPosY());
        default: return "";
    }
}

void OppMessageDescriptor::setFieldValueAsString(omnetpp::any_ptr object, int field, int i, const char *value) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount()){
            base->setFieldValueAsString(object, field, i, value);
            return;
        }
        field -= base->getFieldCount();
    }
    OppMessage *pp = omnetpp::fromAnyPtr<OppMessage>(object); (void)pp;
    switch (field) {
        case FIELD_msgId: pp->setMsgId(string2long(value)); break;
        case FIELD_srcId: pp->setSrcId(string2long(value)); break;
        case FIELD_dstId: pp->setDstId(string2long(value)); break;
        case FIELD_hopCount: pp->setHopCount(string2long(value)); break;
        case FIELD_maxHops: pp->setMaxHops(string2long(value)); break;
        case FIELD_createTime: pp->setCreateTime(string2double(value)); break;
        case FIELD_isEmergency: pp->setIsEmergency(string2bool(value)); break;
        case FIELD_priority: pp->setPriority(string2long(value)); break;
        case FIELD_ttl: pp->setTtl(string2long(value)); break;
        case FIELD_sprayCopies: pp->setSprayCopies(string2long(value)); break;
        case FIELD_msgType: pp->setMsgType(string2long(value)); break;
        case FIELD_srcPosX: pp->setSrcPosX(string2double(value)); break;
        case FIELD_srcPosY: pp->setSrcPosY(string2double(value)); break;
        default: throw omnetpp::cRuntimeError("Cannot set field %d of class 'OppMessage'", field);
    }
}

omnetpp::cValue OppMessageDescriptor::getFieldValue(omnetpp::any_ptr object, int field, int i) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldValue(object,field,i);
        field -= base->getFieldCount();
    }
    OppMessage *pp = omnetpp::fromAnyPtr<OppMessage>(object); (void)pp;
    switch (field) {
        case FIELD_msgId: return pp->getMsgId();
        case FIELD_srcId: return pp->getSrcId();
        case FIELD_dstId: return pp->getDstId();
        case FIELD_hopCount: return pp->getHopCount();
        case FIELD_maxHops: return pp->getMaxHops();
        case FIELD_createTime: return pp->getCreateTime();
        case FIELD_isEmergency: return pp->isEmergency();
        case FIELD_priority: return pp->getPriority();
        case FIELD_ttl: return pp->getTtl();
        case FIELD_sprayCopies: return pp->getSprayCopies();
        case FIELD_msgType: return pp->getMsgType();
        case FIELD_srcPosX: return pp->getSrcPosX();
        case FIELD_srcPosY: return pp->getSrcPosY();
        default: throw omnetpp::cRuntimeError("Cannot return field %d of class 'OppMessage' as cValue -- field index out of range?", field);
    }
}

void OppMessageDescriptor::setFieldValue(omnetpp::any_ptr object, int field, int i, const omnetpp::cValue& value) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount()){
            base->setFieldValue(object, field, i, value);
            return;
        }
        field -= base->getFieldCount();
    }
    OppMessage *pp = omnetpp::fromAnyPtr<OppMessage>(object); (void)pp;
    switch (field) {
        case FIELD_msgId: pp->setMsgId(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_srcId: pp->setSrcId(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_dstId: pp->setDstId(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_hopCount: pp->setHopCount(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_maxHops: pp->setMaxHops(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_createTime: pp->setCreateTime(value.doubleValue()); break;
        case FIELD_isEmergency: pp->setIsEmergency(value.boolValue()); break;
        case FIELD_priority: pp->setPriority(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_ttl: pp->setTtl(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_sprayCopies: pp->setSprayCopies(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_msgType: pp->setMsgType(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_srcPosX: pp->setSrcPosX(value.doubleValue()); break;
        case FIELD_srcPosY: pp->setSrcPosY(value.doubleValue()); break;
        default: throw omnetpp::cRuntimeError("Cannot set field %d of class 'OppMessage'", field);
    }
}

const char *OppMessageDescriptor::getFieldStructName(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldStructName(field);
        field -= base->getFieldCount();
    }
    switch (field) {
        default: return nullptr;
    };
}

omnetpp::any_ptr OppMessageDescriptor::getFieldStructValuePointer(omnetpp::any_ptr object, int field, int i) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldStructValuePointer(object, field, i);
        field -= base->getFieldCount();
    }
    OppMessage *pp = omnetpp::fromAnyPtr<OppMessage>(object); (void)pp;
    switch (field) {
        default: return omnetpp::any_ptr(nullptr);
    }
}

void OppMessageDescriptor::setFieldStructValuePointer(omnetpp::any_ptr object, int field, int i, omnetpp::any_ptr ptr) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount()){
            base->setFieldStructValuePointer(object, field, i, ptr);
            return;
        }
        field -= base->getFieldCount();
    }
    OppMessage *pp = omnetpp::fromAnyPtr<OppMessage>(object); (void)pp;
    switch (field) {
        default: throw omnetpp::cRuntimeError("Cannot set field %d of class 'OppMessage'", field);
    }
}

namespace omnetpp {

}  // namespace omnetpp

